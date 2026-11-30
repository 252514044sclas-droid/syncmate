package com.example.syncmate.data.model

data class FlaggedClause(
    val title: String,
    val clauseText: String,
    val severity: String, // "NONE", "LOW", "MEDIUM", "HIGH", "CRITICAL"
    val explanation: String,
    val recommendation: String,
    val category: String? = null,
    val startOffset: Int? = null,
    val endOffset: Int? = null,
    val confidence: Double? = null,
    val needsReview: Boolean = false
)

data class ContractSummary(
    val id: String,
    val fileName: String,
    val leaseTerm: String?,
    val monthlyRent: Double?,
    val securityDeposit: Double?,
    val extraFees: Map<String, Double>,
    val utilityResponsibilities: List<String>,
    val noticePeriodDays: Int?,
    val subleaseAllowed: Boolean?,
    val flaggedClauses: List<FlaggedClause>,
    val overallRiskScore: Int?, // 0 to 100, or null for NOT_A_LEASE
    val summaryOverview: String,
    val isAnalysisVerified: Boolean = false,
    val documentType: String = "LEASE",
    val modelVersion: String? = null,
    val analysisMode: String? = null,
    val disclaimer: String? = null,
    val lowConfidenceNote: String? = null,
    val verdict: String? = null
)
