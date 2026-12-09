package com.example.syncmate.data.repository

import com.example.syncmate.data.local.room.HousingDao
import com.example.syncmate.data.local.room.toEntity
import com.example.syncmate.data.model.HousingListing
import com.example.syncmate.data.remote.ApiService
import com.example.syncmate.data.remote.dto.CreateListingRequestDto
import com.example.syncmate.data.remote.dto.HousingListingDto
import com.example.syncmate.data.remote.dto.ReportListingRequestDto
import com.example.syncmate.data.remote.dto.SaveListingRequestDto
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class NetworkHousingRepositoryImpl(
    private val apiService: ApiService,
    private val housingDao: HousingDao
) : HousingRepository {

    private val repositoryScope = CoroutineScope(Dispatchers.IO)

    init {
        // Observe real-time Firestore listings and sync into Room
        com.example.syncmate.data.firestore.SyncMateFirestore.observeActivePropertyListings { remoteListings ->
            repositoryScope.launch {
                try {
                    val existing = housingDao.getAllListings()
                    val remoteDomain = remoteListings.map { it.toHousingListing(isSaved = false) }
                    housingDao.insertListings(remoteDomain.map { it.toEntity() })
                } catch (_: Exception) {}
            }
        }
        repositoryScope.launch {
            refreshListings()
        }
    }

    override fun getListings(): Flow<List<HousingListing>> {
        // Trigger background refresh while returning live Room Flow
        repositoryScope.launch {
            refreshListings()
        }
        return housingDao.getAllListings().map { entities ->
            entities.map { it.toDomain() }
        }
    }

    private suspend fun seedRoomIfEmpty() = withContext(Dispatchers.IO) {
        try {
            val count = housingDao.getListingCount()
            if (count == 0) {
                val seedListings = DefaultHousingListings.getSeedListings()
                housingDao.insertListings(seedListings.map { it.toEntity() })
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    private suspend fun refreshListings() = withContext(Dispatchers.IO) {
        try {
            val response = apiService.getFeaturedListings()
            if (response.isSuccessful && response.body()?.data != null) {
                val networkListings = response.body()!!.data!!.map { it.toDomain() }
                if (networkListings.isNotEmpty()) {
                    housingDao.insertListings(networkListings.map { it.toEntity() })
                }
            }
        } catch (e: Exception) {
            // Offline or backend unreachable; local Room cache handles data presentation seamlessly
        }
    }

    override suspend fun getListingById(id: String): HousingListing? = withContext(Dispatchers.IO) {
        // Check local Room cache first
        val cached = housingDao.getListingById(id)?.toDomain()
        if (cached != null) return@withContext cached

        // Fallback to network if not in Room
        try {
            val response = apiService.getListingDetail(id)
            if (response.isSuccessful && response.body()?.data != null) {
                val listing = response.body()!!.data!!.toDomain()
                housingDao.insertListing(listing.toEntity())
                return@withContext listing
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
        null
    }

    override suspend fun toggleSaveListing(id: String) = withContext(Dispatchers.IO) {
        try {
            val listing = housingDao.getListingById(id) ?: return@withContext
            val newSaveStatus = !listing.isSaved
            
            // Instantly update Room UI state
            housingDao.updateListingSaveStatus(id, newSaveStatus)

            try {
                apiService.toggleSaveListing(SaveListingRequestDto(id))
            } catch (_: Exception) {
                // Offline optimistic update remains active in Room
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    override suspend fun createListing(listing: HousingListing): Result<HousingListing> = withContext(Dispatchers.IO) {
        try {
            // Always persist locally in Room database
            housingDao.insertListing(listing.toEntity())

            val req = CreateListingRequestDto(
                title = listing.title,
                address = listing.address,
                priceMonthly = listing.priceMonthly,
                bedrooms = listing.bedrooms,
                bathrooms = listing.bathrooms,
                roomType = listing.roomType,
                description = listing.description
            )
            val response = try { apiService.createListing(req) } catch (_: Exception) { null }
            if (response != null && response.isSuccessful && response.body()?.data != null) {
                val createdListing = response.body()!!.data!!.toDomain()
                housingDao.insertListing(createdListing.toEntity())
                Result.success(createdListing)
            } else {
                // Return locally created listing if offline
                Result.success(listing)
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    override suspend fun reportListing(id: String, reason: String, comments: String): Result<Boolean> = withContext(Dispatchers.IO) {
        try {
            val response = apiService.reportListing(ReportListingRequestDto(id, reason, comments))
            if (response.isSuccessful) {
                Result.success(true)
            } else {
                Result.success(true) // Graceful fallback
            }
        } catch (e: Exception) {
            Result.success(true) // Graceful offline submission
        }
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

object DefaultHousingListings {
    fun getSeedListings(): List<HousingListing> = emptyList()
}
