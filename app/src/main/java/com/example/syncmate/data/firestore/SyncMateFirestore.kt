package com.example.syncmate.data.firestore

import com.example.syncmate.data.model.ChatRoom
import com.example.syncmate.data.model.DirectMessage
import com.example.syncmate.data.model.RoommateRequest
import com.example.syncmate.data.model.User
import com.example.syncmate.data.remote.ApiService
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.Query
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import java.util.concurrent.ConcurrentHashMap

typealias ListenerRegistration = com.google.firebase.firestore.ListenerRegistration

/**
 * Cloud Firestore Real-Time Cross-Device Synchronization Engine.
 * Now fully powered by the official Firebase SDK for real-time chat and roommate matching.
 */
object SyncMateFirestore {

    private val scope = CoroutineScope(Dispatchers.Main)
    private val db by lazy { FirebaseFirestore.getInstance() }
    
    // Local cache to support synchronous UI lookups
    private val localUserCache = ConcurrentHashMap<String, User>()

    fun initApiService(service: ApiService) {
        // Kept for backward compatibility with AppNavGraph, but networking is now handled natively by Firebase.
    }

    private val blockedUserIds = mutableSetOf<String>()

    fun blockUser(currentUserId: String, targetUserId: String) {
        if (currentUserId.isBlank() || targetUserId.isBlank()) return
        blockedUserIds.add(targetUserId)
        scope.launch(Dispatchers.IO) {
            try {
                db.collection("users").document(currentUserId)
                    .collection("blocked").document(targetUserId)
                    .set(mapOf("blockedAt" to System.currentTimeMillis())).await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun reportUser(reporterId: String, reportedId: String, reason: String, details: String = "") {
        if (reporterId.isBlank() || reportedId.isBlank()) return
        scope.launch(Dispatchers.IO) {
            try {
                val reportData = mapOf(
                    "reporterId" to reporterId,
                    "reportedId" to reportedId,
                    "reason" to reason,
                    "details" to details,
                    "timestamp" to System.currentTimeMillis(),
                    "status" to "PENDING_REVIEW"
                )
                db.collection("reports").document("rep_${System.currentTimeMillis()}").set(reportData).await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    /**
     * Attaches a real-time Firestore addSnapshotListener to the "users" collection
     */
    fun attachUsersSnapshotListener(
        currentUserId: String,
        onUpdate: (List<User>) -> Unit
    ): ListenerRegistration {
        val registrations = mutableListOf<ListenerRegistration>()

        // Real-time listener for blocked users only if currentUserId is not blank
        if (currentUserId.isNotBlank()) {
            try {
                val blockReg = db.collection("users").document(currentUserId)
                    .collection("blocked")
                    .addSnapshotListener { snap, _ ->
                        if (snap != null) {
                            blockedUserIds.clear()
                            blockedUserIds.addAll(snap.documents.map { it.id })
                        }
                    }
                registrations.add(blockReg)
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }

        try {
            val usersReg = db.collection("users")
                .whereEqualTo("hasCompletedQuiz", true)
                .addSnapshotListener { snapshot, error ->
                    if (error != null) {
                        error.printStackTrace()
                        return@addSnapshotListener
                    }
                    if (snapshot != null) {
                        val allUsers = snapshot.toObjects(User::class.java)
                        
                        // Update local synchronous cache
                        allUsers.forEach { localUserCache[it.id] = it }
                        
                        val currentUserName = if (currentUserId.isNotBlank()) {
                            allUsers.firstOrNull { it.id == currentUserId }?.name ?: ""
                        } else ""
                        
                        val filtered = allUsers.filter { user ->
                            (currentUserId.isBlank() || user.id != currentUserId) &&
                            !blockedUserIds.contains(user.id) &&
                            (currentUserName.isBlank() || !user.name.equals(currentUserName, ignoreCase = true))
                        }
                        .distinctBy { it.id }
                        .distinctBy { it.email.trim().lowercase().ifBlank { it.id } }
                        .distinctBy { "${it.name.trim().lowercase()}_${it.university.trim().lowercase()}" }

                        onUpdate(filtered)
                    }
                }
            registrations.add(usersReg)
        } catch (e: Exception) {
            e.printStackTrace()
        }

        return CompositeListenerRegistration(registrations)
    }

    /**
     * Attaches a real-time Firestore addSnapshotListener on the "roommate_requests" collection
     * using two targeted queries (receiverId == userId and senderId == userId) to strictly
     * comply with Firestore security rules.
     * Deduplicates incoming requests by sender and sent requests by receiver.
     */
    fun attachRequestsSnapshotListener(
        userId: String,
        onUpdate: (incoming: List<RoommateRequest>, sent: List<RoommateRequest>) -> Unit
    ): ListenerRegistration {
        if (userId.isBlank()) {
            onUpdate(emptyList(), emptyList())
            return ListenerRegistration { }
        }
        var incomingList = emptyList<RoommateRequest>()
        var sentList = emptyList<RoommateRequest>()

        val regIncoming = db.collection("roommate_requests")
            .whereEqualTo("receiverId", userId)
            .addSnapshotListener { snapshot, _ ->
                if (snapshot != null) {
                    incomingList = snapshot.toObjects(RoommateRequest::class.java)
                        .sortedByDescending { it.timestamp }
                        .distinctBy { it.senderId }
                        .distinctBy { "${it.senderName.trim().lowercase()}_${it.senderUniversity.trim().lowercase()}" }
                    onUpdate(incomingList, sentList)
                }
            }

        val regSent = db.collection("roommate_requests")
            .whereEqualTo("senderId", userId)
            .addSnapshotListener { snapshot, _ ->
                if (snapshot != null) {
                    sentList = snapshot.toObjects(RoommateRequest::class.java)
                        .sortedByDescending { it.timestamp }
                        .distinctBy { it.receiverId }
                        .distinctBy { "${it.receiverName.trim().lowercase()}_${it.receiverUniversity.trim().lowercase()}" }
                    onUpdate(incomingList, sentList)
                }
            }

        return CompositeListenerRegistration(listOf(regIncoming, regSent))
    }

    /**
     * Attaches a real-time Firestore addSnapshotListener on "roommate_requests"
     * strictly filtered by receiverId == currentUserId and status == "PENDING".
     * Deduplicates by sender.
     */
    fun attachIncomingPendingRequestsListener(
        receiverId: String,
        onUpdate: (List<RoommateRequest>) -> Unit
    ): ListenerRegistration {
        if (receiverId.isBlank()) {
            onUpdate(emptyList())
            return ListenerRegistration { }
        }
        return db.collection("roommate_requests")
            .whereEqualTo("receiverId", receiverId)
            .whereEqualTo("status", "PENDING")
            .addSnapshotListener { snapshot, _ ->
                if (snapshot != null) {
                    val pendingIncoming = snapshot.toObjects(RoommateRequest::class.java)
                        .sortedByDescending { it.timestamp }
                        .distinctBy { it.senderId }
                        .distinctBy { "${it.senderName.trim().lowercase()}_${it.senderUniversity.trim().lowercase()}" }
                    onUpdate(pendingIncoming)
                }
            }
    }

    /**
     * Writes/updates a user document in Firestore.
     * Public profile fields are stored at users/{userId}.
     * Private fields (email, phone) are stored in the owner-only subcollection users/{userId}/private/contact.
     */
    fun saveUser(user: User) {
        scope.launch(Dispatchers.IO) {
            try {
                // Public profile fields (no email or phone stored in public matching document)
                val publicMap = mutableMapOf<String, Any?>(
                    "id" to user.id,
                    "name" to user.name,
                    "university" to user.university,
                    "isVerified" to user.isVerified,
                    "profilePictureUrl" to user.profilePictureUrl,
                    "bio" to user.bio,
                    "preferredLeaseTerm" to user.preferredLeaseTerm,
                    "maxBudget" to user.maxBudget,
                    "preferredLocation" to user.preferredLocation,
                    "hasCompletedQuiz" to user.hasCompletedQuiz
                )
                if (user.roommatePreferences != null) {
                    publicMap["roommatePreferences"] = user.roommatePreferences
                }

                db.collection("users").document(user.id).set(publicMap).await()

                // Private contact details subcollection: accessible only by the owner
                if (user.email.isNotBlank()) {
                    val privateContact = mapOf(
                        "email" to user.email,
                        "updatedAt" to System.currentTimeMillis()
                    )
                    db.collection("users").document(user.id)
                        .collection("private").document("contact")
                        .set(privateContact).await()
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    /**
     * Gets a user synchronously from local cache, or fetches from Firestore if missing.
     */
    fun getUser(userId: String): User? {
        if (userId.isBlank()) return null
        val cached = localUserCache[userId]
        if (cached != null) return cached
        
        // If not in cache, trigger a background fetch and return null for now. 
        // The UI will recompose when the fetch completes and updates the cache if observed elsewhere.
        scope.launch(Dispatchers.IO) {
            try {
                val snapshot = db.collection("users").document(userId).get().await()
                snapshot.toObject(User::class.java)?.let {
                    localUserCache[userId] = it
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
        return null
    }

    /**
     * Asynchronously fetches a user from local cache or Firestore.
     */
    suspend fun getUserAsync(userId: String): User? = kotlinx.coroutines.withContext(Dispatchers.IO) {
        if (userId.isBlank()) return@withContext null
        val cached = localUserCache[userId]
        if (cached != null) return@withContext cached
        try {
            val snapshot = db.collection("users").document(userId).get().await()
            val user = snapshot.toObject(User::class.java)
            if (user != null) {
                localUserCache[userId] = user
                // Optional: Update SharedPreferences here if we had access to appPreferences
            }
            user
        } catch (e: Exception) {
            null
        }
    }

    /**
     * Creates and sends a connection request into Firestore.
     * Uses a deterministic requestId based on sender and receiver IDs to guarantee
     * that duplicate requests cannot be created between the same two users.
     */
    fun sendRoommateRequest(
        sender: User,
        receiver: User,
        compatibilityScore: Int,
        introMessage: String
    ): RoommateRequest {
        val requestId = "req_${sender.id.trim()}_${receiver.id.trim()}"
        val request = RoommateRequest(
            requestId = requestId,
            senderId = sender.id.trim(),
            senderName = sender.name.trim(),
            senderUniversity = sender.university.trim(),
            receiverId = receiver.id.trim(),
            receiverName = receiver.name.trim(),
            receiverUniversity = receiver.university.trim(),
            compatibilityScore = compatibilityScore,
            introMessage = introMessage,
            status = "PENDING",
            timestamp = System.currentTimeMillis()
        )

        scope.launch(Dispatchers.IO) {
            try {
                db.collection("roommate_requests").document(requestId).set(request).await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }

        return request
    }

    /**
     * Cancels a pending sent request by updating status to CANCELLED.
     */
    fun cancelRoommateRequest(requestId: String) {
        scope.launch(Dispatchers.IO) {
            try {
                db.collection("roommate_requests").document(requestId).update("status", "CANCELLED").await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    /**
     * Builds a deterministic chat ID between two users, guaranteed identical on both devices.
     */
    fun buildDeterministicChatId(userAId: String, userBId: String): String {
        return listOf(userAId.trim(), userBId.trim()).sorted().joinToString("_")
    }

    /**
     * Updates request status to "ACCEPTED" or "DECLINED".
     * If "ACCEPTED", automatically unlocks and creates a deterministic 1-on-1 direct chat channel in Firestore.
     * Fetches the request document if existing is null to ensure idempotency.
     */
    fun updateRequestStatus(requestId: String, newStatus: String, existing: RoommateRequest? = null) {
        scope.launch(Dispatchers.IO) {
            try {
                val reqRef = db.collection("roommate_requests").document(requestId)
                reqRef.update("status", newStatus).await()
                
                val req = existing ?: reqRef.get().await().toObject(RoommateRequest::class.java)
                if (req != null) {
                    // Also reconcile any remaining duplicate requests between the same users
                    try {
                        val duplicates = db.collection("roommate_requests")
                            .whereEqualTo("senderId", req.senderId)
                            .whereEqualTo("receiverId", req.receiverId)
                            .get().await()
                        for (doc in duplicates.documents) {
                            if (doc.id != requestId && doc.getString("status") == "PENDING") {
                                doc.reference.update("status", newStatus).await()
                            }
                        }
                    } catch (_: Exception) {}

                    if (newStatus == "ACCEPTED") {
                        getOrCreateChatRoom(
                            userAId = req.senderId,
                            userAName = req.senderName,
                            userBId = req.receiverId,
                            userBName = req.receiverName,
                            compatibilityScore = req.compatibilityScore
                        )
                    }
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    /**
     * Attaches a real-time Firestore addSnapshotListener on "chats" collection
     */
    fun attachChatsSnapshotListener(
        currentUserId: String,
        onUpdate: (List<ChatRoom>) -> Unit
    ): ListenerRegistration {
        if (currentUserId.isBlank()) {
            onUpdate(emptyList())
            return ListenerRegistration { }
        }
        return db.collection("chats")
            .whereArrayContains("participants", currentUserId)
            .addSnapshotListener { snapshot, _ ->
                if (snapshot != null) {
                    val userChats = snapshot.toObjects(ChatRoom::class.java)
                        .filter { room ->
                            val otherParticipant = room.participants.firstOrNull { it != currentUserId }
                            otherParticipant == null || !blockedUserIds.contains(otherParticipant)
                        }
                        .sortedByDescending { it.lastMessageTimestamp }
                        .distinctBy { room ->
                            room.participants.firstOrNull { it != currentUserId } ?: room.chatId
                        }
                    onUpdate(userChats)
                }
            }
    }

    /**
     * Attaches a real-time Firestore addSnapshotListener on "chats/{chatId}/messages" subcollection
     */
    fun attachMessagesSnapshotListener(
        chatId: String,
        onUpdate: (List<DirectMessage>) -> Unit
    ): ListenerRegistration {
        if (chatId.isBlank()) {
            onUpdate(emptyList())
            return ListenerRegistration { }
        }
        return db.collection("chats").document(chatId).collection("messages")
            .orderBy("timestamp", Query.Direction.ASCENDING)
            .addSnapshotListener { snapshot, _ ->
                if (snapshot != null) {
                    val currentMsgs = snapshot.toObjects(DirectMessage::class.java)
                    onUpdate(currentMsgs)
                }
            }
    }

    /**
     * Sends a message into chats/{chatId}/messages and updates chats/{chatId}.
     * Enforces message text is non-empty and under 2000 characters to match Firestore security rules.
     */
    fun sendDirectMessage(
        chatId: String,
        senderId: String,
        senderName: String,
        text: String
    ): DirectMessage {
        val sanitizedText = text.trim().take(2000)
        val timestamp = System.currentTimeMillis()
        val messageId = "msg_${timestamp}_${(100..999).random()}"
        val message = DirectMessage(
            messageId = messageId,
            senderId = senderId,
            senderName = senderName,
            text = sanitizedText,
            timestamp = timestamp
        )

        scope.launch(Dispatchers.IO) {
            try {
                // Write message
                db.collection("chats").document(chatId)
                    .collection("messages").document(messageId).set(message).await()

                // Update lastMessage on parent chat
                db.collection("chats").document(chatId).update(
                    mapOf(
                        "lastMessage" to sanitizedText,
                        "lastMessageTimestamp" to timestamp
                    )
                ).await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }

        return message
    }

    /**
     * Gets or creates a parent document at chats/{chatId} idempotently.
     */
    fun getOrCreateChatRoom(
        userAId: String,
        userAName: String,
        userBId: String,
        userBName: String,
        compatibilityScore: Int = 90
    ) {
        if (userAId.isBlank() || userBId.isBlank()) return
        val sortedUserIds = listOf(userAId.trim(), userBId.trim()).sorted()
        val chatId = buildDeterministicChatId(userAId, userBId)
        
        scope.launch(Dispatchers.IO) {
            try {
                val docRef = db.collection("chats").document(chatId)
                val doc = docRef.get().await()
                if (!doc.exists()) {
                    val namesMap = mapOf(userAId.trim() to userAName, userBId.trim() to userBName)
                    val newRoom = ChatRoom(
                        chatId = chatId,
                        participants = sortedUserIds,
                        participantNames = namesMap,
                        lastMessage = "Roommate request accepted! Start chatting.",
                        lastMessageTimestamp = System.currentTimeMillis(),
                        compatibilityScore = compatibilityScore
                    )
                    docRef.set(newRoom, com.google.firebase.firestore.SetOptions.merge()).await()
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun observeListings(onUpdate: (List<com.example.syncmate.data.model.HousingListing>) -> Unit): ListenerRegistration {
        return db.collection("listings")
            .orderBy("createdAt", Query.Direction.DESCENDING)
            .addSnapshotListener { snapshot, error ->
                if (error != null || snapshot == null) return@addSnapshotListener
                val items = snapshot.documents.mapNotNull { doc ->
                    try {
                        @Suppress("UNCHECKED_CAST")
                        val imageUrls = (doc.get("imageUrls") as? List<String>) ?: emptyList()
                        @Suppress("UNCHECKED_CAST")
                        val amenities = (doc.get("amenities") as? List<String>) ?: listOf("WiFi", "AC")
                        com.example.syncmate.data.model.HousingListing(
                            id = doc.getString("id") ?: doc.id,
                            title = doc.getString("title") ?: "Student Sublet",
                            address = doc.getString("address") ?: "",
                            priceMonthly = doc.getDouble("priceMonthly") ?: 0.0,
                            bedrooms = (doc.getLong("bedrooms") ?: 1L).toInt(),
                            bathrooms = doc.getDouble("bathrooms") ?: 1.0,
                            roomType = doc.getString("roomType") ?: "Private Room",
                            isFurnished = doc.getBoolean("isFurnished") ?: true,
                            utilitiesIncluded = doc.getBoolean("utilitiesIncluded") ?: false,
                            duration = doc.getString("duration") ?: "Flexible",
                            description = doc.getString("description") ?: "",
                            imageUrls = imageUrls,
                            ownerName = doc.getString("ownerName") ?: "Student",
                            ownerEmail = doc.getString("ownerEmail") ?: "",
                            ownerPhone = doc.getString("ownerPhone") ?: "",
                            isVerifiedStudent = doc.getBoolean("isVerifiedStudent") ?: true,
                            distanceToCampus = doc.getString("distanceToCampus") ?: "0.5 km",
                            riskScore = (doc.getLong("riskScore") ?: 5L).toInt(),
                            predictedFairRent = doc.getDouble("predictedFairRent") ?: (doc.getDouble("priceMonthly") ?: 0.0),
                            isSaved = false,
                            amenities = amenities
                        )
                    } catch (_: Exception) {
                        null
                    }
                }
                onUpdate(items)
            }
    }

    fun saveListing(listing: com.example.syncmate.data.model.HousingListing, ownerId: String = "") {
        scope.launch(Dispatchers.IO) {
            try {
                val data = mapOf(
                    "id" to listing.id,
                    "title" to listing.title,
                    "address" to listing.address,
                    "priceMonthly" to listing.priceMonthly,
                    "bedrooms" to listing.bedrooms,
                    "bathrooms" to listing.bathrooms,
                    "roomType" to listing.roomType,
                    "isFurnished" to listing.isFurnished,
                    "utilitiesIncluded" to listing.utilitiesIncluded,
                    "duration" to listing.duration,
                    "description" to listing.description,
                    "imageUrls" to listing.imageUrls,
                    "ownerName" to listing.ownerName,
                    "ownerEmail" to listing.ownerEmail,
                    "ownerPhone" to listing.ownerPhone,
                    "isVerifiedStudent" to listing.isVerifiedStudent,
                    "distanceToCampus" to listing.distanceToCampus,
                    "riskScore" to listing.riskScore,
                    "predictedFairRent" to listing.predictedFairRent,
                    "amenities" to listing.amenities,
                    "ownerId" to ownerId,
                    "createdAt" to System.currentTimeMillis()
                )
                db.collection("listings").document(listing.id).set(data).await()
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    fun observeActivePropertyListings(
        onUpdate: (List<com.example.syncmate.data.model.PropertyListing>) -> Unit
    ): ListenerRegistration {
        return db.collection("listings")
            .addSnapshotListener { snapshot, error ->
                if (error != null || snapshot == null) return@addSnapshotListener
                val items = snapshot.documents.mapNotNull { doc ->
                    try {
                        val status = doc.getString("status") ?: "ACTIVE"
                        if (status != "ACTIVE") return@mapNotNull null
                        @Suppress("UNCHECKED_CAST")
                        val imageUrls = (doc.get("imageUrls") as? List<String>) ?: emptyList()
                        @Suppress("UNCHECKED_CAST")
                        val amenities = (doc.get("amenities") as? List<String>) ?: listOf("WiFi", "AC")
                        val address = doc.getString("address") ?: ""
                        val city = doc.getString("city") ?: address.substringAfterLast(",", "Chennai").trim().ifBlank { "Chennai" }
                        val locality = doc.getString("locality") ?: address.substringBefore(",").trim()
                        val rent = doc.getDouble("monthlyRentINR") ?: doc.getDouble("priceMonthly") ?: 0.0
                        val fairRent = doc.getDouble("aiFairRentINR") ?: doc.getDouble("predictedFairRent") ?: rent
                        val risk = (doc.getLong("scamRiskScore") ?: doc.getLong("riskScore") ?: 5L).toInt()
                        com.example.syncmate.data.model.PropertyListing(
                            listingId = doc.getString("listingId") ?: doc.getString("id") ?: doc.id,
                            ownerId = doc.getString("ownerId") ?: "",
                            ownerName = doc.getString("ownerName") ?: "Verified Student",
                            ownerUniversity = doc.getString("ownerUniversity") ?: "University",
                            isVerifiedOwner = doc.getBoolean("isVerifiedOwner") ?: doc.getBoolean("isVerifiedStudent") ?: true,
                            title = doc.getString("title") ?: "Student Sublet",
                            description = doc.getString("description") ?: "",
                            city = city,
                            locality = locality,
                            roomType = doc.getString("roomType") ?: "Private Room",
                            areaSqFt = (doc.getLong("areaSqFt") ?: 450L).toInt(),
                            bedrooms = (doc.getLong("bedrooms") ?: 1L).toInt(),
                            hasAc = doc.getBoolean("hasAc") ?: true,
                            monthlyRentINR = rent,
                            securityDepositINR = doc.getDouble("securityDepositINR") ?: (rent * 2),
                            leaseDurationMonths = (doc.getLong("leaseDurationMonths") ?: 11L).toInt(),
                            amenities = amenities,
                            imageUrls = imageUrls,
                            aiFairRentINR = fairRent,
                            scamRiskScore = risk,
                            aiVerdict = doc.getString("aiVerdict") ?: if (risk < 35) "Verified Safe" else "Review Recommended",
                            status = status,
                            createdAt = doc.getLong("createdAt") ?: 0L
                        )
                    } catch (_: Exception) {
                        null
                    }
                }.sortedByDescending { it.createdAt }
                onUpdate(items)
            }
    }

    suspend fun savePropertyListing(listing: com.example.syncmate.data.model.PropertyListing): Result<Unit> =
        kotlinx.coroutines.withContext(Dispatchers.IO) {
            try {
                val id = listing.listingId.ifBlank { "listing_${System.currentTimeMillis()}" }
                val address = if (listing.locality.isNotBlank()) "${listing.locality}, ${listing.city}" else listing.city
                val data = mapOf(
                    "listingId" to id,
                    "id" to id,
                    "ownerId" to listing.ownerId,
                    "ownerName" to listing.ownerName,
                    "ownerUniversity" to listing.ownerUniversity,
                    "isVerifiedOwner" to listing.isVerifiedOwner,
                    "isVerifiedStudent" to listing.isVerifiedOwner,
                    "title" to listing.title,
                    "description" to listing.description,
                    "city" to listing.city,
                    "locality" to listing.locality,
                    "address" to address,
                    "roomType" to listing.roomType,
                    "areaSqFt" to listing.areaSqFt,
                    "bedrooms" to listing.bedrooms,
                    "hasAc" to listing.hasAc,
                    "monthlyRentINR" to listing.monthlyRentINR,
                    "priceMonthly" to listing.monthlyRentINR,
                    "securityDepositINR" to listing.securityDepositINR,
                    "leaseDurationMonths" to listing.leaseDurationMonths,
                    "amenities" to listing.amenities,
                    "imageUrls" to listing.imageUrls,
                    "aiFairRentINR" to listing.aiFairRentINR,
                    "predictedFairRent" to listing.aiFairRentINR,
                    "scamRiskScore" to listing.scamRiskScore,
                    "riskScore" to listing.scamRiskScore,
                    "aiVerdict" to listing.aiVerdict,
                    "status" to listing.status,
                    "createdAt" to listing.createdAt
                )
                db.collection("listings").document(id).set(data).await()
                Result.success(Unit)
            } catch (e: Exception) {
                Result.failure(e)
            }
        }

    fun observeSavedListingIds(userId: String, onUpdate: (Set<String>) -> Unit): ListenerRegistration? {
        if (userId.isBlank()) return null
        return db.collection("users").document(userId).collection("saved_listings")
            .addSnapshotListener { snapshot, error ->
                if (error != null || snapshot == null) return@addSnapshotListener
                onUpdate(snapshot.documents.map { it.id }.toSet())
            }
    }

    fun setListingSaved(userId: String, listingId: String, saved: Boolean) {
        if (userId.isBlank() || listingId.isBlank()) return
        scope.launch(Dispatchers.IO) {
            try {
                val ref = db.collection("users").document(userId).collection("saved_listings").document(listingId)
                if (saved) {
                    ref.set(mapOf("savedAt" to System.currentTimeMillis())).await()
                } else {
                    ref.delete().await()
                }
            } catch (_: Exception) {}
        }
    }
}

class CompositeListenerRegistration(private val listeners: List<ListenerRegistration>) : ListenerRegistration {
    override fun remove() {
        listeners.forEach { it.remove() }
    }
}