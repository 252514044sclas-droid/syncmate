package com.example.syncmate.viewmodel

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.syncmate.data.firestore.SyncMateFirestore
import com.example.syncmate.data.model.PropertyListing
import com.example.syncmate.data.remote.ApiService
import com.example.syncmate.data.remote.dto.PredictionRequestDto
import com.example.syncmate.data.remote.dto.ScanListingRequestDto
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class PostListingUiState(
    val isSubmitting: Boolean = false,
    val error: String? = null,
    val submittedSuccessfully: Boolean = false
)

class PostListingViewModel(
    private val apiService: ApiService? = null
) : ViewModel() {

    private val _uiState = MutableStateFlow(PostListingUiState())
    val uiState: StateFlow<PostListingUiState> = _uiState.asStateFlow()

    fun submitListing(
        title: String,
        city: String,
        locality: String,
        roomType: String,
        areaSqFt: Int,
        bedrooms: Int,
        hasAc: Boolean,
        monthlyRentINR: Double,
        securityDepositINR: Double,
        leaseDurationMonths: Int,
        description: String,
        amenities: List<String>,
        imageUrls: List<String>,
        onSuccess: () -> Unit
    ) {
        if (title.isBlank() || locality.isBlank() || monthlyRentINR <= 0) {
            _uiState.update { it.copy(error = "Please enter a title, locality, and valid monthly rent.") }
            return
        }

        viewModelScope.launch {
            _uiState.update { it.copy(isSubmitting = true, error = null) }

            val firebaseUser = FirebaseAuth.getInstance().currentUser
            val uid = firebaseUser?.uid ?: "anonymous"
            val userProfile = if (uid != "anonymous") SyncMateFirestore.getUserAsync(uid) else null

            // 1. AI Fair-Rent Prediction (POST /predict_rent)
            var aiFairRent = monthlyRentINR
            if (apiService != null) {
                try {
                    val rentRes = apiService.predictRent(
                        PredictionRequestDto(
                            location = "$locality, $city",
                            squareFeet = areaSqFt,
                            bedrooms = bedrooms,
                            bathrooms = 1.0,
                            roomType = roomType,
                            facilities = amenities,
                            leaseDurationMonths = leaseDurationMonths
                        )
                    )
                    val pred = rentRes.body()?.data
                    if (rentRes.isSuccessful && pred != null) {
                        aiFairRent = pred.predictedFairRent
                    }
                } catch (_: Exception) {}
            }

            // 2. AI Scam & Lexical Risk Scan (POST /scan_listing)
            var scamRisk = 8
            var aiVerdict = "Verified Safe"
            if (apiService != null) {
                try {
                    val scanRes = apiService.scanListing(
                        ScanListingRequestDto(
                            description = description,
                            price = monthlyRentINR,
                            imageUrls = imageUrls,
                            title = title
                        )
                    )
                    val scanData = scanRes.body()?.data
                    if (scanRes.isSuccessful && scanData != null) {
                        scamRisk = scanData.riskScore
                        aiVerdict = if (scamRisk < 35) "Verified Safe" else "Review Recommended"
                    }
                } catch (_: Exception) {}
            }

            val finalImages = if (imageUrls.isNotEmpty()) {
                imageUrls
            } else {
                listOf("https://commons.wikimedia.org/wiki/Special:FilePath/Hostel_accomodation_at_NCR.jpg")
            }

            val listing = PropertyListing(
                listingId = "listing_${System.currentTimeMillis()}",
                ownerId = uid,
                ownerName = userProfile?.name?.ifBlank { firebaseUser?.displayName ?: "Student Host" } ?: "Student Host",
                ownerUniversity = userProfile?.university?.ifBlank { "University" } ?: "University",
                isVerifiedOwner = userProfile?.isVerified ?: true,
                title = title.trim(),
                description = description.trim(),
                city = city.trim(),
                locality = locality.trim(),
                roomType = roomType,
                areaSqFt = areaSqFt,
                bedrooms = bedrooms,
                hasAc = hasAc,
                monthlyRentINR = monthlyRentINR,
                securityDepositINR = securityDepositINR,
                leaseDurationMonths = leaseDurationMonths,
                amenities = amenities,
                imageUrls = finalImages,
                aiFairRentINR = aiFairRent,
                scamRiskScore = scamRisk,
                aiVerdict = aiVerdict,
                status = "ACTIVE",
                createdAt = System.currentTimeMillis()
            )

            val result = SyncMateFirestore.savePropertyListing(listing)
            result.onSuccess {
                _uiState.update { it.copy(isSubmitting = false, submittedSuccessfully = true) }
                onSuccess()
            }.onFailure { ex ->
                _uiState.update { it.copy(isSubmitting = false, error = ex.message ?: "Failed to publish listing.") }
            }
        }
    }
}
