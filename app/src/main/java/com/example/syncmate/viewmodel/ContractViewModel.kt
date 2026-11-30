package com.example.syncmate.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.syncmate.data.model.ContractSummary
import com.example.syncmate.data.repository.ContractRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class ContractUiState(
    val isLoading: Boolean = false,
    val selectedFileName: String? = null,
    val summary: ContractSummary? = null,
    val error: String? = null,
    val feedbackMessage: String? = null
)

class ContractViewModel(
    private val contractRepository: ContractRepository
) : ViewModel() {

    private val _uiState = MutableStateFlow(ContractUiState())
    val uiState: StateFlow<ContractUiState> = _uiState.asStateFlow()

    fun analyzeContract(fileName: String, fileBytes: ByteArray? = null, onSuccess: (() -> Unit)? = null) {
        _uiState.value = _uiState.value.copy(
            selectedFileName = fileName,
            summary = null,
            isLoading = true,
            error = null,
            feedbackMessage = null
        )
        viewModelScope.launch {
            val result = contractRepository.analyzeContractDocument(fileName, fileBytes)
            result.onSuccess { summary ->
                _uiState.value = _uiState.value.copy(isLoading = false, summary = summary)
                onSuccess?.invoke()
            }.onFailure { ex ->
                _uiState.value = _uiState.value.copy(isLoading = false, error = ex.message ?: "Contract analysis failed")
            }
        }
    }

    fun submitClauseFeedback(
        clauseText: String,
        feedbackType: String,
        predictedCategory: String? = null,
        suggestedCategory: String? = null,
        consentGiven: Boolean
    ) {
        viewModelScope.launch {
            val res = contractRepository.submitClauseFeedback(
                clauseText = clauseText,
                feedbackType = feedbackType,
                predictedCategory = predictedCategory,
                suggestedCategory = suggestedCategory,
                consentGiven = consentGiven
            )
            res.onSuccess {
                _uiState.value = _uiState.value.copy(feedbackMessage = "Thank you! Feedback queued for human review.")
            }.onFailure { ex ->
                _uiState.value = _uiState.value.copy(feedbackMessage = ex.message ?: "Feedback could not be sent.")
            }
        }
    }

    fun clearFeedbackMessage() {
        _uiState.value = _uiState.value.copy(feedbackMessage = null)
    }

    fun resetState() {
        _uiState.value = ContractUiState()
    }
}

// Backward-compatible alias for ContractGuardViewModel
typealias ContractGuardViewModel = ContractViewModel
