package com.example.syncmate.viewmodel

import androidx.lifecycle.ViewModel
import com.example.syncmate.data.firestore.SyncMateFirestore
import com.example.syncmate.data.model.PropertyListing
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.ListenerRegistration
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update

data class ExploreUiState(
    val isLoading: Boolean = true,
    val allListings: List<PropertyListing> = emptyList(),
    val filteredListings: List<PropertyListing> = emptyList(),
    val savedIds: Set<String> = emptySet(),
    val searchQuery: String = "",
    val selectedRoomType: String = "All",
    val maxBudgetINR: Double? = null,
    val verifiedSafeOnly: Boolean = false
)

class ExploreViewModel : ViewModel() {
    private val _uiState = MutableStateFlow(ExploreUiState())
    val uiState: StateFlow<ExploreUiState> = _uiState.asStateFlow()

    private var listingsListener: ListenerRegistration? = null
    private var savedListener: ListenerRegistration? = null

    init {
        listingsListener = SyncMateFirestore.observeActivePropertyListings { listings ->
            _uiState.update { state ->
                val updated = state.copy(isLoading = false, allListings = listings)
                updated.copy(filteredListings = applyFilters(updated))
            }
        }
        val uid = FirebaseAuth.getInstance().currentUser?.uid ?: ""
        if (uid.isNotBlank()) {
            savedListener = SyncMateFirestore.observeSavedListingIds(uid) { ids ->
                _uiState.update { it.copy(savedIds = ids) }
            }
        }
    }

    fun updateSearchQuery(query: String) {
        _uiState.update { state ->
            val updated = state.copy(searchQuery = query)
            updated.copy(filteredListings = applyFilters(updated))
        }
    }

    fun selectRoomType(roomType: String) {
        _uiState.update { state ->
            val updated = state.copy(selectedRoomType = roomType)
            updated.copy(filteredListings = applyFilters(updated))
        }
    }

    fun selectMaxBudget(maxBudget: Double?) {
        _uiState.update { state ->
            val updated = state.copy(maxBudgetINR = maxBudget)
            updated.copy(filteredListings = applyFilters(updated))
        }
    }

    fun toggleVerifiedSafeOnly() {
        _uiState.update { state ->
            val updated = state.copy(verifiedSafeOnly = !state.verifiedSafeOnly)
            updated.copy(filteredListings = applyFilters(updated))
        }
    }

    fun toggleSave(listingId: String) {
        val uid = FirebaseAuth.getInstance().currentUser?.uid ?: return
        val currentlySaved = listingId in _uiState.value.savedIds
        SyncMateFirestore.setListingSaved(uid, listingId, !currentlySaved)
    }

    private fun applyFilters(state: ExploreUiState): List<PropertyListing> {
        val q = state.searchQuery.trim().lowercase()
        return state.allListings.filter { item ->
            val matchesQuery = q.isEmpty() ||
                item.title.lowercase().contains(q) ||
                item.locality.lowercase().contains(q) ||
                item.city.lowercase().contains(q) ||
                item.ownerUniversity.lowercase().contains(q)

            val matchesRoom = state.selectedRoomType == "All" ||
                item.roomType.equals(state.selectedRoomType, ignoreCase = true)

            val matchesBudget = state.maxBudgetINR == null ||
                item.monthlyRentINR <= state.maxBudgetINR

            val matchesSafe = !state.verifiedSafeOnly || item.scamRiskScore < 35

            matchesQuery && matchesRoom && matchesBudget && matchesSafe
        }
    }

    override fun onCleared() {
        super.onCleared()
        listingsListener?.remove()
        savedListener?.remove()
    }
}
