package com.example.syncmate.data.remote.dto

import com.google.gson.annotations.SerializedName

data class AnalyzeContractRequestDto(
    @SerializedName("file_name") val fileName: String,
    @SerializedName("file_base64") val fileBase64: String? = null,
    @SerializedName("contract_text") val contractText: String? = null
)

data class FlaggedClauseDto(
    @SerializedName("title", alternate = ["clause_title", "name"])
    val title: String = "Flagged Clause",

    @SerializedName("clause_text", alternate = ["clauseText", "raw_clause"])
    val clauseText: String = "",

    @SerializedName("severity")
    val severity: String = "MEDIUM",

    @SerializedName("explanation", alternate = ["description", "reason"])
    val explanation: String = "",

    @SerializedName("recommendation", alternate = ["advice", "suggestion"])
    val recommendation: String = "",

    @SerializedName("category")
    val category: String? = null,

    @SerializedName("start_offset")
    val startOffset: Int? = null,

    @SerializedName("end_offset")
    val endOffset: Int? = null,

    @SerializedName("confidence")
    val confidence: Double? = null,

    @SerializedName("needs_review")
    val needsReview: Boolean = false
)

data class ContractSummaryDto(
    @SerializedName("id")
    val id: String = "",

    @SerializedName("file_name")
    val fileName: String = "",

    @SerializedName("lease_term")
    val leaseTerm: String? = null,

    @SerializedName("monthly_rent")
    val monthlyRent: Double? = null,

    @SerializedName("security_deposit")
    val securityDeposit: Double? = null,

    @SerializedName("extra_fees")
    val extraFees: Map<String, Double> = emptyMap(),

    @SerializedName("utility_responsibilities")
    val utilityResponsibilities: List<String> = emptyList(),

    @SerializedName("notice_period_days")
    val noticePeriodDays: Int? = null,

    @SerializedName("sublease_allowed")
    val subleaseAllowed: Boolean? = null,

    @SerializedName("flagged_clauses")
    val flaggedClauses: List<FlaggedClauseDto> = emptyList(),

    @SerializedName("overall_risk_score")
    val overallRiskScore: Int? = null,

    @SerializedName("summary_overview")
    val summaryOverview: String = "",

    @SerializedName("is_analysis_verified")
    val isAnalysisVerified: Boolean = true,

    @SerializedName("document_type")
    val documentType: String? = "LEASE",

    @SerializedName("model_version")
    val modelVersion: String? = null,

    @SerializedName("analysis_mode")
    val analysisMode: String? = null,

    @SerializedName("disclaimer")
    val disclaimer: String? = null,

    @SerializedName("low_confidence_note")
    val lowConfidenceNote: String? = null,

    @SerializedName("verdict")
    val verdict: String? = null
)

data class ContractFeedbackRequestDto(
    @SerializedName("clause_text") val clauseText: String,
    @SerializedName("feedback_type") val feedbackType: String,
    @SerializedName("predicted_category") val predictedCategory: String? = null,
    @SerializedName("suggested_category") val suggestedCategory: String? = null,
    @SerializedName("consent_given") val consentGiven: Boolean
)
