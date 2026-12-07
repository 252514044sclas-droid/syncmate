package com.example.syncmate.ui.screens.contractsummary

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.FormatQuote
import androidx.compose.material.icons.filled.Gavel
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.syncmate.ui.components.AppHeader
import com.example.syncmate.ui.components.StatBadge
import com.example.syncmate.ui.theme.AmberWarning
import com.example.syncmate.ui.theme.EmeraldSuccess
import com.example.syncmate.ui.theme.IndigoPrimary
import com.example.syncmate.ui.theme.RoseError
import com.example.syncmate.ui.theme.SlateBackground
import com.example.syncmate.ui.theme.SlateCard
import com.example.syncmate.ui.theme.SlateCardBorder
import com.example.syncmate.ui.theme.TextPrimary
import com.example.syncmate.ui.theme.TextSecondary
import com.example.syncmate.util.CurrencyFormatter
import com.example.syncmate.viewmodel.ContractViewModel

@Composable
fun ContractSummaryScreen(
    contractViewModel: ContractViewModel,
    onNavigateBack: () -> Unit
) {
    val uiState by contractViewModel.uiState.collectAsStateWithLifecycle()
    val summary = uiState.summary
    var pendingFeedback by remember { mutableStateOf<Triple<String, String, String?>?>(null) } // (clauseText, feedbackType, category)
    var consentChecked by remember { mutableStateOf(false) }
    var showMissedClauseDialog by remember { mutableStateOf(false) }
    var missedClauseText by remember { mutableStateOf("") }
    var missedClauseConsent by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(SlateBackground)
            .safeDrawingPadding()
    ) {
        AppHeader(
            title = "Detailed Legal Analysis",
            onBackClick = onNavigateBack
        )

        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(20.dp)
        ) {
            Text(
                text = "Clause-by-Clause Legal Audit",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold,
                color = TextPrimary
            )

            if (summary == null) {
                Text(
                    text = "No contract currently analyzed. Please upload a contract first.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = TextSecondary,
                    modifier = Modifier.padding(top = 16.dp)
                )
            } else {
                Spacer(modifier = Modifier.height(16.dp))

                val isNotALease = summary.documentType == "NOT_A_LEASE"
                val riskScore = summary.overallRiskScore ?: 0
                val badgeColor = when {
                    isNotALease -> IndigoPrimary
                    riskScore >= 70 -> RoseError
                    riskScore >= 35 -> AmberWarning
                    else -> EmeraldSuccess
                }

                // Summary Overview Card
                Card(
                    shape = RoundedCornerShape(16.dp),
                    colors = CardDefaults.cardColors(containerColor = SlateCard),
                    modifier = Modifier
                        .fillMaxWidth()
                        .border(1.dp, badgeColor.copy(alpha = 0.5f), RoundedCornerShape(16.dp))
                ) {
                    Column(modifier = Modifier.padding(20.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Text(
                                text = if (isNotALease) "Document Check" else "Key Agreement Terms",
                                style = MaterialTheme.typography.titleLarge,
                                fontWeight = FontWeight.Bold,
                                color = IndigoPrimary
                            )
                            StatBadge(
                                text = if (isNotALease) "NOT A LEASE" else "${summary.overallRiskScore ?: 0}% RISK",
                                backgroundColor = badgeColor
                            )
                        }

                        if (!summary.modelVersion.isNullOrBlank() || !summary.analysisMode.isNullOrBlank()) {
                            Text(
                                text = "Engine: ${summary.analysisMode ?: "IN_HOUSE_ML"} (${summary.modelVersion ?: "v1"})",
                                style = MaterialTheme.typography.labelSmall,
                                color = TextSecondary,
                                modifier = Modifier.padding(top = 4.dp)
                            )
                        }

                        if (!summary.lowConfidenceNote.isNullOrBlank()) {
                            Text(
                                text = summary.lowConfidenceNote,
                                style = MaterialTheme.typography.bodySmall,
                                color = AmberWarning,
                                modifier = Modifier.padding(top = 8.dp)
                            )
                        }

                        if (!isNotALease) {
                            Spacer(modifier = Modifier.height(14.dp))

                            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(text = "Lease Duration:", color = TextSecondary)
                                Text(
                                    text = summary.leaseTerm ?: "Not mentioned",
                                    color = TextPrimary,
                                    fontWeight = FontWeight.Bold
                                )
                            }

                            Row(modifier = Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(text = "Monthly Rent:", color = TextSecondary)
                                Text(
                                    text = summary.monthlyRent?.let { CurrencyFormatter.formatInr(it) } ?: "Not mentioned",
                                    color = if (summary.monthlyRent != null) EmeraldSuccess else TextSecondary,
                                    fontWeight = FontWeight.Bold
                                )
                            }

                            Row(modifier = Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(text = "Security Deposit:", color = TextSecondary)
                                Text(
                                    text = summary.securityDeposit?.let { CurrencyFormatter.formatInr(it) } ?: "Not mentioned",
                                    color = TextPrimary,
                                    fontWeight = FontWeight.Bold
                                )
                            }

                            Row(modifier = Modifier.fillMaxWidth().padding(top = 8.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(text = "Notice Period:", color = TextSecondary)
                                Text(
                                    text = summary.noticePeriodDays?.let { "$it Days" } ?: "Not mentioned",
                                    color = TextPrimary,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                        } else {
                            Spacer(modifier = Modifier.height(10.dp))
                            Text(
                                text = summary.summaryOverview,
                                style = MaterialTheme.typography.bodyMedium,
                                color = TextPrimary
                            )
                        }

                        if (!summary.disclaimer.isNullOrBlank()) {
                            Text(
                                text = summary.disclaimer,
                                style = MaterialTheme.typography.labelSmall,
                                color = TextSecondary,
                                modifier = Modifier.padding(top = 12.dp)
                            )
                        }
                    }
                }

                Spacer(modifier = Modifier.height(16.dp))

                if (!isNotALease) {
                    val riskScore = summary.overallRiskScore ?: 0
                    val highCount = summary.flaggedClauses.count {
                        it.severity.equals("HIGH", true) || it.severity.equals("CRITICAL", true)
                    }
                    val hasCritical = summary.flaggedClauses.any { it.severity.equals("CRITICAL", true) }
                    val positives = mutableListOf<String>()
                    val risks = mutableListOf<String>()

                    if (summary.flaggedClauses.isEmpty()) {
                        positives.add("No risky or unfair clauses detected in the agreement.")
                    } else if (highCount == 0) {
                        positives.add("No high-severity or critical legal traps detected.")
                    }
                    val rent = summary.monthlyRent
                    val deposit = summary.securityDeposit
                    if (rent != null && deposit != null) {
                        if (deposit <= rent * 2.0) {
                            positives.add("Security deposit is within standard 2-month housing norms.")
                        } else {
                            risks.add("Security deposit exceeds 2x monthly rent.")
                        }
                    }
                    summary.noticePeriodDays?.let { days ->
                        if (days <= 30) positives.add("Reasonable $days-day notice period.")
                        else if (days > 45) risks.add("Long $days-day notice period limits flexibility.")
                    }
                    if (highCount > 0) {
                        risks.add("$highCount high/critical clause(s) require negotiation before signing.")
                    } else if (summary.flaggedClauses.isNotEmpty()) {
                        risks.add("${summary.flaggedClauses.size} clause(s) flagged for review.")
                    }
                    if (positives.isEmpty()) {
                        positives.add("Standard lease structure recognized—verify terms before paying.")
                    }

                    val (decisionLabel, decisionColor, headline) = when {
                        riskScore >= 60 || hasCritical || (rent != null && deposit != null && deposit > rent * 3.0) ->
                            Triple("NOT RECOMMENDED AS-IS", androidx.compose.ui.graphics.Color(0xFFEF4444), "High legal or financial risk detected. Renegotiate before signing.")
                        riskScore >= 30 || highCount > 0 || summary.flaggedClauses.size >= 3 ->
                            Triple("NEGOTIATE FIRST", AmberWarning, "Worth considering if you negotiate the flagged clauses in writing.")
                        else ->
                            Triple("WORTH LEASING", EmeraldSuccess, "Overall terms look student-friendly with low legal risk.")
                    }

                    Card(
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = SlateCard),
                        modifier = Modifier
                            .fillMaxWidth()
                            .border(1.dp, decisionColor.copy(alpha = 0.5f), RoundedCornerShape(16.dp))
                    ) {
                        Column(modifier = Modifier.padding(16.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    text = "Worth Leasing / Renting?",
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.Bold,
                                    color = TextPrimary
                                )
                                StatBadge(text = decisionLabel, backgroundColor = decisionColor)
                            }
                            Text(
                                text = headline,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextSecondary,
                                modifier = Modifier.padding(top = 6.dp, bottom = 10.dp)
                            )
                            Text(
                                text = "Positive Signals",
                                style = MaterialTheme.typography.labelMedium,
                                fontWeight = FontWeight.Bold,
                                color = EmeraldSuccess
                            )
                            positives.forEach { p ->
                                Text(
                                    text = "• $p",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = TextSecondary,
                                    modifier = Modifier.padding(top = 2.dp)
                                )
                            }
                            if (risks.isNotEmpty()) {
                                Spacer(modifier = Modifier.height(8.dp))
                                Text(
                                    text = "Key Risks",
                                    style = MaterialTheme.typography.labelMedium,
                                    fontWeight = FontWeight.Bold,
                                    color = AmberWarning
                                )
                                risks.forEach { r ->
                                    Text(
                                        text = "• $r",
                                        style = MaterialTheme.typography.bodySmall,
                                        color = TextSecondary,
                                        modifier = Modifier.padding(top = 2.dp)
                                    )
                                }
                            }
                        }
                    }

                    Spacer(modifier = Modifier.height(20.dp))
                }

                Text(
                    text = "Flagged Clauses Requiring Negotiation (${summary.flaggedClauses.size})",
                    style = MaterialTheme.typography.titleLarge,
                    fontWeight = FontWeight.Bold,
                    color = TextPrimary
                )
                Text(
                    text = "Review the highlighted contract sentences and actionable advice below before signing or paying deposits.",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    modifier = Modifier.padding(top = 4.dp, bottom = 12.dp)
                )

                summary.flaggedClauses.forEach { clause ->
                    val isCritical = clause.severity.equals("CRITICAL", ignoreCase = true)
                    val isHigh = clause.severity.equals("HIGH", ignoreCase = true)
                    val sevColor = when {
                        isCritical -> RoseError
                        isHigh -> AmberWarning
                        else -> IndigoPrimary
                    }

                    Spacer(modifier = Modifier.height(8.dp))
                    Card(
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(containerColor = SlateCard),
                        modifier = Modifier
                            .fillMaxWidth()
                            .border(1.dp, SlateCardBorder, RoundedCornerShape(16.dp))
                    ) {
                        Column(modifier = Modifier.padding(18.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Text(
                                    text = clause.title,
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.Bold,
                                    color = TextPrimary,
                                    modifier = Modifier.weight(1f)
                                )
                                StatBadge(
                                    text = clause.severity.uppercase(),
                                    backgroundColor = sevColor
                                )
                            }

                            // Quoted contract sentence in highlighted quote box
                            if (clause.clauseText.isNotBlank()) {
                                Spacer(modifier = Modifier.height(12.dp))
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = MaterialTheme.colorScheme.surfaceVariant,
                                    border = BorderStroke(1.dp, MaterialTheme.colorScheme.outlineVariant)
                                ) {
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .padding(14.dp),
                                        verticalAlignment = Alignment.Top
                                    ) {
                                        Icon(
                                            imageVector = Icons.Default.FormatQuote,
                                            contentDescription = "Quoted Text",
                                            tint = IndigoPrimary,
                                            modifier = Modifier.size(20.dp)
                                        )
                                        Spacer(modifier = Modifier.width(10.dp))
                                        Text(
                                            text = "\"${clause.clauseText}\"",
                                            style = MaterialTheme.typography.bodySmall.copy(
                                                fontStyle = FontStyle.Italic,
                                                lineHeight = 18.sp
                                            ),
                                            color = MaterialTheme.colorScheme.onSurface
                                        )
                                    }
                                }
                            }

                            if (clause.explanation.isNotBlank()) {
                                Spacer(modifier = Modifier.height(10.dp))
                                Text(
                                    text = clause.explanation,
                                    style = MaterialTheme.typography.bodyMedium,
                                    color = TextSecondary
                                )
                            }

                            // Actionable negotiation advice
                            if (clause.recommendation.isNotBlank()) {
                                Spacer(modifier = Modifier.height(12.dp))
                                Surface(
                                    shape = RoundedCornerShape(10.dp),
                                    color = IndigoPrimary.copy(alpha = 0.12f),
                                    border = BorderStroke(1.dp, IndigoPrimary.copy(alpha = 0.35f))
                                ) {
                                    Column(modifier = Modifier.padding(12.dp)) {
                                        Row(verticalAlignment = Alignment.CenterVertically) {
                                            Icon(
                                                imageVector = Icons.Default.Gavel,
                                                contentDescription = null,
                                                tint = IndigoPrimary,
                                                modifier = Modifier.size(16.dp)
                                            )
                                            Spacer(modifier = Modifier.width(6.dp))
                                            Text(
                                                text = "What to Demand Before Signing:",
                                                style = MaterialTheme.typography.labelSmall,
                                                fontWeight = FontWeight.Bold,
                                                color = IndigoPrimary
                                            )
                                        }
                                        Spacer(modifier = Modifier.height(4.dp))
                                        Text(
                                            text = clause.recommendation,
                                            style = MaterialTheme.typography.bodySmall,
                                            fontWeight = FontWeight.Medium,
                                            color = TextPrimary
                                        )
                                    }
                                }
                            }

                            if (clause.needsReview) {
                                Text(
                                    text = "Needs human review (uncertain model confidence)",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = AmberWarning,
                                    modifier = Modifier.padding(top = 8.dp)
                                )
                            }

                            Row(
                                modifier = Modifier.fillMaxWidth().padding(top = 10.dp),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                TextButton(
                                    onClick = {
                                        consentChecked = false
                                        pendingFeedback = Triple(clause.clauseText, "helpful", clause.category)
                                    }
                                ) {
                                    Text("Helpful", color = EmeraldSuccess)
                                }
                                TextButton(
                                    onClick = {
                                        consentChecked = false
                                        pendingFeedback = Triple(clause.clauseText, "not_correct", clause.category)
                                    }
                                ) {
                                    Text("Not correct", color = AmberWarning)
                                }
                            }
                        }
                    }
                }

                Spacer(modifier = Modifier.height(16.dp))

                OutlinedButton(
                    onClick = {
                        missedClauseText = ""
                        missedClauseConsent = false
                        showMissedClauseDialog = true
                    },
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text("Report a risky clause we missed", color = IndigoPrimary)
                }

                uiState.feedbackMessage?.let { msg ->
                    Text(
                        text = msg,
                        style = MaterialTheme.typography.bodySmall,
                        color = EmeraldSuccess,
                        modifier = Modifier.padding(top = 8.dp)
                    )
                }
            }

            Spacer(modifier = Modifier.height(24.dp))
        }
    }

    pendingFeedback?.let { (clauseText, fbType, category) ->
        AlertDialog(
            onDismissRequest = { pendingFeedback = null },
            title = { Text("Submit Clause Feedback") },
            text = {
                Column {
                    Text(
                        "With your consent, only the anonymized clause text and your feedback will be queued for human review to improve Contract Guard."
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = consentChecked, onCheckedChange = { consentChecked = it })
                        Text("I consent to share this anonymized clause for review.")
                    }
                }
            },
            confirmButton = {
                TextButton(
                    enabled = consentChecked,
                    onClick = {
                        contractViewModel.submitClauseFeedback(
                            clauseText = clauseText,
                            feedbackType = fbType,
                            predictedCategory = category,
                            consentGiven = true
                        )
                        pendingFeedback = null
                    }
                ) { Text("Submit") }
            },
            dismissButton = {
                TextButton(onClick = { pendingFeedback = null }) { Text("Cancel") }
            }
        )
    }

    if (showMissedClauseDialog) {
        AlertDialog(
            onDismissRequest = { showMissedClauseDialog = false },
            title = { Text("Report a Missed Risky Clause") },
            text = {
                Column {
                    OutlinedTextField(
                        value = missedClauseText,
                        onValueChange = { missedClauseText = it },
                        label = { Text("Paste the clause text (remove personal info)") },
                        modifier = Modifier.fillMaxWidth()
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = missedClauseConsent, onCheckedChange = { missedClauseConsent = it })
                        Text("I consent to queue this anonymized clause for review.")
                    }
                }
            },
            confirmButton = {
                TextButton(
                    enabled = missedClauseConsent && missedClauseText.trim().length >= 5,
                    onClick = {
                        contractViewModel.submitClauseFeedback(
                            clauseText = missedClauseText.trim(),
                            feedbackType = "missed_risky_clause",
                            consentGiven = true
                        )
                        showMissedClauseDialog = false
                    }
                ) { Text("Send") }
            },
            dismissButton = {
                TextButton(onClick = { showMissedClauseDialog = false }) { Text("Cancel") }
            }
        )
    }
}

