package com.example.syncmate.data.repository

import com.example.syncmate.data.model.ContractSummary
import com.example.syncmate.data.model.FlaggedClause
import com.example.syncmate.data.remote.ApiService
import com.example.syncmate.data.remote.dto.AnalyzeContractRequestDto
import com.example.syncmate.data.remote.dto.ContractFeedbackRequestDto
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

interface ContractRepository {
    suspend fun analyzeContractDocument(fileName: String, fileBytes: ByteArray? = null): Result<ContractSummary>
    suspend fun submitClauseFeedback(
        clauseText: String,
        feedbackType: String,
        predictedCategory: String? = null,
        suggestedCategory: String? = null,
        consentGiven: Boolean
    ): Result<Unit>
}

typealias ContractGuardRepository = ContractRepository

class NetworkContractRepositoryImpl(
    private val apiService: ApiService? = null
) : ContractRepository {

    override suspend fun analyzeContractDocument(
        fileName: String,
        fileBytes: ByteArray?
    ): Result<ContractSummary> = withContext(Dispatchers.IO) {
        if (apiService == null) {
            return@withContext Result.failure(Exception("Contract Guard service is not initialized."))
        }

        try {
            val response = if (fileBytes != null) {
                val mediaType = "application/octet-stream".toMediaTypeOrNull()
                val reqBody = fileBytes.toRequestBody(mediaType)
                val part = MultipartBody.Part.createFormData("file", fileName, reqBody)
                apiService.analyzeContractMultipart(part)
            } else {
                apiService.analyzeContract(
                    AnalyzeContractRequestDto(fileName = fileName)
                )
            }

            if (response.isSuccessful && response.body()?.data != null) {
                val data = response.body()!!.data!!
                val mappedClauses = data.flaggedClauses.map { clause ->
                    FlaggedClause(
                        title = clause.title.ifEmpty { "Flagged Clause" },
                        clauseText = clause.clauseText.ifEmpty { "Clause identified in agreement" },
                        severity = clause.severity.ifEmpty { "MEDIUM" },
                        explanation = clause.explanation.ifEmpty { "Review this clause carefully before signing." },
                        recommendation = clause.recommendation.ifEmpty { "Request clarification or modification from landlord." },
                        category = clause.category,
                        startOffset = clause.startOffset,
                        endOffset = clause.endOffset,
                        confidence = clause.confidence,
                        needsReview = clause.needsReview
                    )
                }

                Result.success(
                    ContractSummary(
                        id = data.id,
                        fileName = data.fileName.ifEmpty { fileName },
                        leaseTerm = data.leaseTerm,
                        monthlyRent = data.monthlyRent,
                        securityDeposit = data.securityDeposit,
                        extraFees = data.extraFees,
                        utilityResponsibilities = data.utilityResponsibilities,
                        noticePeriodDays = data.noticePeriodDays,
                        subleaseAllowed = data.subleaseAllowed,
                        flaggedClauses = mappedClauses,
                        overallRiskScore = data.overallRiskScore,
                        summaryOverview = data.summaryOverview,
                        isAnalysisVerified = data.isAnalysisVerified,
                        documentType = data.documentType ?: "LEASE",
                        modelVersion = data.modelVersion,
                        analysisMode = data.analysisMode,
                        disclaimer = data.disclaimer,
                        lowConfidenceNote = data.lowConfidenceNote,
                        verdict = data.verdict
                    )
                )
            } else {
                val rawErr = response.errorBody()?.string()
                val parsedDetail = rawErr?.let {
                    try { JSONObject(it).optString("detail").takeIf { d -> d.isNotBlank() } } catch (_: Exception) { null }
                }
                val errorMsg = parsedDetail
                    ?: response.body()?.message
                    ?: "Contract Guard error (HTTP ${response.code()})."
                Result.failure(Exception(errorMsg))
            }
        } catch (e: Exception) {
            Result.failure(Exception("Cannot reach Contract Guard server: ${e.localizedMessage ?: e.message}"))
        }
    }

    override suspend fun submitClauseFeedback(
        clauseText: String,
        feedbackType: String,
        predictedCategory: String?,
        suggestedCategory: String?,
        consentGiven: Boolean
    ): Result<Unit> = withContext(Dispatchers.IO) {
        if (apiService == null) {
            return@withContext Result.failure(Exception("Contract Guard service is not initialized."))
        }
        if (!consentGiven) {
            return@withContext Result.failure(Exception("Explicit opt-in consent is required."))
        }
        try {
            val res = apiService.submitContractFeedback(
                ContractFeedbackRequestDto(
                    clauseText = clauseText,
                    feedbackType = feedbackType,
                    predictedCategory = predictedCategory,
                    suggestedCategory = suggestedCategory,
                    consentGiven = consentGiven
                )
            )
            if (res.isSuccessful) {
                Result.success(Unit)
            } else {
                Result.failure(Exception("Feedback failed (HTTP ${res.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(Exception("Could not submit feedback: ${e.localizedMessage ?: e.message}"))
        }
    }
}
