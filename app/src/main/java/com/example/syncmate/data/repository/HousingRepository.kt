package com.example.syncmate.data.repository

import com.example.syncmate.data.model.HousingListing
import com.example.syncmate.data.remote.ApiService
import com.example.syncmate.data.remote.dto.CreateListingRequestDto
import com.example.syncmate.data.remote.dto.HousingListingDto
import com.example.syncmate.data.remote.dto.ReportListingRequestDto
import com.example.syncmate.data.remote.dto.SaveListingRequestDto
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow

interface HousingRepository {
    fun getListings(): Flow<List<HousingListing>>
    suspend fun getListingById(id: String): HousingListing?
    suspend fun toggleSaveListing(id: String)
    suspend fun createListing(listing: HousingListing): Result<HousingListing>
    suspend fun reportListing(id: String, reason: String, comments: String): Result<Boolean>
}

class MockHousingRepositoryImpl(
    private val apiService: ApiService? = null
) : HousingRepository {
    private val mockListings = MutableStateFlow<List<HousingListing>>(emptyList())
    private var savedIds = emptySet<String>()

    override fun getListings(): Flow<List<HousingListing>> = mockListings.asStateFlow()

    init {
        val uid = com.google.firebase.auth.FirebaseAuth.getInstance().currentUser?.uid ?: ""
        if (uid.isNotBlank()) {
            com.example.syncmate.data.firestore.SyncMateFirestore.observeSavedListingIds(uid) { ids ->
                savedIds = ids
                mockListings.value = mockListings.value.map { it.copy(isSaved = it.id in savedIds) }
            }
        }
        com.example.syncmate.data.firestore.SyncMateFirestore.observeActivePropertyListings { remoteListings ->
            mockListings.value = remoteListings.map { it.toHousingListing(isSaved = it.listingId in savedIds) }
        }
    }

    override suspend fun getListingById(id: String): HousingListing? {
        if (apiService != null) {
            try {
                val res = apiService.getListingDetail(id)
                if (res.isSuccessful && res.body()?.data != null) {
                    return res.body()!!.data!!.toDomain()
                }
            } catch (_: Exception) {}
        }
        return mockListings.value.find { it.id == id }
    }

    override suspend fun toggleSaveListing(id: String) {
        if (apiService != null) {
            try {
                apiService.toggleSaveListing(SaveListingRequestDto(id))
            } catch (_: Exception) {}
        }
        var nowSaved = false
        mockListings.value = mockListings.value.map { listing ->
            if (listing.id == id) {
                nowSaved = !listing.isSaved
                listing.copy(isSaved = nowSaved)
            } else listing
        }
        val uid = com.google.firebase.auth.FirebaseAuth.getInstance().currentUser?.uid ?: ""
        if (uid.isNotBlank()) {
            com.example.syncmate.data.firestore.SyncMateFirestore.setListingSaved(uid, id, nowSaved)
        }
    }

    override suspend fun createListing(listing: HousingListing): Result<HousingListing> {
        if (apiService != null) {
            try {
                val req = CreateListingRequestDto(
                    title = listing.title,
                    address = listing.address,
                    priceMonthly = listing.priceMonthly,
                    bedrooms = listing.bedrooms,
                    bathrooms = listing.bathrooms,
                    roomType = listing.roomType,
                    description = listing.description
                )
                val res = apiService.createListing(req)
                if (res.isSuccessful && res.body()?.data != null) {
                    val created = res.body()!!.data!!.toDomain()
                    val newListings = mockListings.value.toMutableList()
                    newListings.add(0, created)
                    mockListings.value = newListings
                    val uid = com.google.firebase.auth.FirebaseAuth.getInstance().currentUser?.uid ?: ""
                    com.example.syncmate.data.firestore.SyncMateFirestore.saveListing(created, uid)
                    return Result.success(created)
                }
            } catch (_: Exception) {}
        }

        delay(800)
        val newListings = mockListings.value.toMutableList()
        newListings.add(0, listing)
        mockListings.value = newListings
        return Result.success(listing)
    }

    override suspend fun reportListing(id: String, reason: String, comments: String): Result<Boolean> {
        if (apiService != null) {
            try {
                val res = apiService.reportListing(ReportListingRequestDto(id, reason, comments))
                if (res.isSuccessful) return Result.success(true)
            } catch (_: Exception) {}
        }
        delay(600)
        return Result.success(true)
    }

    private fun HousingListingDto.toDomain() = HousingListing(
        id = id,
        title = title,
        address = address,
        priceMonthly = priceMonthly,
        bedrooms = bedrooms,
        bathrooms = bathrooms,
        roomType = roomType,
        isFurnished = isFurnished,
        utilitiesIncluded = utilitiesIncluded,
        duration = duration,
        description = description,
        imageUrls = imageUrls,
        ownerName = ownerName,
        ownerEmail = ownerEmail,
        ownerPhone = ownerPhone,
        isVerifiedStudent = isVerifiedStudent,
        distanceToCampus = distanceToCampus,
        riskScore = riskScore,
        predictedFairRent = predictedFairRent,
        isSaved = isSaved,
        amenities = amenities
    )
}
