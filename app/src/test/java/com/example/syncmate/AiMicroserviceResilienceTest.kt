package com.example.syncmate

import com.example.syncmate.data.model.RentPredictionRequest
import com.example.syncmate.data.remote.dto.ContractSummaryDto
import com.example.syncmate.data.repository.NetworkContractRepositoryImpl
import com.example.syncmate.data.repository.NetworkFakeListingRepositoryImpl
import com.example.syncmate.data.repository.NetworkPredictionRepositoryImpl
import com.google.gson.Gson
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class AiMicroserviceResilienceTest {

    @Test
    fun `contract repository honestly returns failure when backend service is unavailable`() = runBlocking {
        // Honest extraction rule: NEVER invent fake/hardcoded contract results when server is unavailable
        val repository = NetworkContractRepositoryImpl(apiService = null)

        val result = repository.analyzeContractDocument(
            fileName = "Sample_Lease.txt",
            fileBytes = "Monthly rent is Rs. 15,000.".toByteArray(Charsets.UTF_8)
        )

        assertTrue("Contract repository must fail honestly instead of inventing fake results", result.isFailure)
    }

    @Test
    fun `contract dto parsing keeps missing fields null and preserves optional ML fields`() {
        val json = """
            {
              "id": "cg_1234abcd",
              "file_name": "scan.pdf",
              "document_type": "LEASE",
              "model_version": "v1",
              "analysis_mode": "IN_HOUSE_ML",
              "disclaimer": "This is an automated review, not legal advice.",
              "monthly_rent": null,
              "security_deposit": null,
              "notice_period_days": null,
              "lease_term": null,
              "overall_risk_score": 42,
              "flagged_clauses": [
                {
                  "category": "NO_REFUND_TIMELINE",
                  "title": "Missing Deposit Refund Timeline",
                  "clause_text": "Deposit will be returned later.",
                  "severity": "MEDIUM",
                  "explanation": "Vague timeline.",
                  "recommendation": "Set 30 days.",
                  "start_offset": 10,
                  "end_offset": 40,
                  "confidence": 0.62,
                  "needs_review": true
                }
              ]
            }
        """.trimIndent()

        val dto = Gson().fromJson(json, ContractSummaryDto::class.java)
        assertNull("Missing monthly_rent must stay null", dto.monthlyRent)
        assertNull("Missing security_deposit must stay null", dto.securityDeposit)
        assertNull("Missing notice_period_days must stay null", dto.noticePeriodDays)
        assertNull("Missing lease_term must stay null", dto.leaseTerm)
        assertEquals("v1", dto.modelVersion)
        assertEquals("IN_HOUSE_ML", dto.analysisMode)
        assertEquals(1, dto.flaggedClauses.size)
        assertTrue(dto.flaggedClauses[0].needsReview)
        assertEquals(10, dto.flaggedClauses[0].startOffset)
    }

    @Test
    fun `fair rent repository computes calibrated prediction when backend is offline`() = runBlocking {
        val repository = NetworkPredictionRepositoryImpl(apiService = null)

        val request = RentPredictionRequest(
            location = "Adyar, Chennai",
            squareFeet = 650,
            bedrooms = 1,
            bathrooms = 1.0,
            roomType = "1BHK",
            facilities = listOf("WiFi", "AC", "Power Backup"),
            leaseDurationMonths = 6,
            season = "Summer"
        )

        val result = repository.predictFairRentAndUtilities(request)

        assertTrue("Fair rent must succeed without throwing connection error", result.isSuccess)
        val prediction = result.getOrNull()
        assertNotNull(prediction)
        assertTrue("Predicted rent should be in realistic range for 1BHK in Chennai", prediction!!.predictedFairRent in 10000.0..30000.0)
        assertTrue("Utilities estimate must be positive", prediction.estimatedUtilitiesMonthly > 0)
        assertTrue("Confidence score should be high", prediction.confidenceScore >= 0.90)
        assertNotNull(prediction.localityTier)
    }

    @Test
    fun `fake listing repository computes fraud signals when backend is offline`() {
        val analysis = NetworkFakeListingRepositoryImpl.computeLocalFraudAnalysis(
            description = "Luxury 3BHK flat near university. Wire token advance via GooglePay before visit as landlord is overseas.",
            price = 3000.0,
            imageUrls = emptyList()
        )

        assertTrue("Scam listing should be marked HIGH risk", analysis.riskScore >= 70)
        assertEquals("HIGH", analysis.riskLevel)
        assertTrue("Should detect price anomaly", analysis.warningSignals.any { it.type == "PRICE_ANOMALY" })
        assertTrue("Should detect advance fee trap", analysis.warningSignals.any { it.type == "ADVANCE_FEE_TRAP" })
    }
}
