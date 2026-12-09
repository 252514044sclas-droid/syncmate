package com.example.syncmate.ui.screens.search

import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.syncmate.ui.components.AmbientLiveBackground
import com.example.syncmate.ui.components.AppHeader
import com.example.syncmate.ui.components.AppTextField
import com.example.syncmate.ui.components.ErrorMessage
import com.example.syncmate.ui.components.PrimaryButton
import com.example.syncmate.ui.theme.SlateBackground
import com.example.syncmate.ui.theme.TextPrimary
import com.example.syncmate.ui.theme.TextSecondary
import com.example.syncmate.viewmodel.PostListingViewModel

@Composable
fun PostListingScreen(
    viewModel: PostListingViewModel,
    onNavigateBack: () -> Unit
) {
    val uiState by viewModel.uiState.collectAsStateWithLifecycle()

    var title by remember { mutableStateOf("") }
    var city by remember { mutableStateOf("Chennai") }
    var locality by remember { mutableStateOf("") }
    var roomType by remember { mutableStateOf("Private Room") }
    var areaSqFt by remember { mutableStateOf("450") }
    var bedrooms by remember { mutableStateOf("1") }
    var hasAc by remember { mutableStateOf(true) }
    var monthlyRent by remember { mutableStateOf("") }
    var securityDeposit by remember { mutableStateOf("") }
    var leaseDuration by remember { mutableStateOf("11") }
    var description by remember { mutableStateOf("") }
    val context = androidx.compose.ui.platform.LocalContext.current
    var selectedAmenities by remember { mutableStateOf(setOf("WiFi", "AC")) }
    var selectedImageUrls by remember { mutableStateOf<List<String>>(emptyList()) }

    val localities = listOf(
        "Potheri", "Kattankulathur", "Adyar", "Guindy", "Sholinganallur",
        "Velachery", "Tambaram", "Koramangala", "Madhapur", "Kothrud"
    )
    val roomTypes = listOf("Shared PG", "Private Room", "Studio", "1BHK", "2BHK", "3BHK")
    val amenityOptions = listOf("WiFi", "AC", "Washing Machine", "Power Backup", "Parking", "Meals Included")

    val photoPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.GetMultipleContents()
    ) { uris: List<Uri> ->
        val encoded = uris.take(5).mapNotNull { uri ->
            try {
                val original = context.contentResolver.openInputStream(uri)?.use {
                    android.graphics.BitmapFactory.decodeStream(it)
                } ?: return@mapNotNull null
                val maxDim = 720
                val scale = minOf(1f, maxDim.toFloat() / maxOf(original.width, original.height))
                val scaled = android.graphics.Bitmap.createScaledBitmap(
                    original,
                    (original.width * scale).toInt().coerceAtLeast(1),
                    (original.height * scale).toInt().coerceAtLeast(1),
                    true
                )
                val out = java.io.ByteArrayOutputStream()
                scaled.compress(android.graphics.Bitmap.CompressFormat.JPEG, 72, out)
                "data:image/jpeg;base64," + android.util.Base64.encodeToString(out.toByteArray(), android.util.Base64.NO_WRAP)
            } catch (_: Exception) {
                null
            }
        }
        selectedImageUrls = (selectedImageUrls + encoded).take(5)
    }

    AmbientLiveBackground(modifier = Modifier.fillMaxSize().background(SlateBackground)) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .safeDrawingPadding()
        ) {
            AppHeader(title = "Post Property / Sublet", onBackClick = onNavigateBack)

            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .imePadding()
                    .verticalScroll(rememberScrollState())
                    .padding(16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text(
                    text = "Zero-Brokerage Student Listing",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    color = TextPrimary
                )
                Text(
                    text = "Our AI automatically checks fair rent & scam risk before publishing live.",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary
                )

                if (uiState.error != null) {
                    ErrorMessage(message = uiState.error!!)
                }

                AppTextField(value = title, onValueChange = { title = it }, label = "Listing Title", placeholder = "e.g. Furnished 1BHK near SRM Potheri")
                AppTextField(value = city, onValueChange = { city = it }, label = "City", placeholder = "Chennai")
                AppTextField(value = locality, onValueChange = { locality = it }, label = "Locality", placeholder = "e.g. Potheri, Adyar, Guindy")

                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    localities.filter { locality.isBlank() || it.contains(locality, ignoreCase = true) }
                        .take(6)
                        .forEach { suggestion ->
                            AssistChip(
                                onClick = { locality = suggestion },
                                label = { Text(suggestion) }
                            )
                        }
                }

                Text("Room Type", style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    roomTypes.forEach { type ->
                        FilterChip(
                            selected = roomType == type,
                            onClick = { roomType = type },
                            label = { Text(type) }
                        )
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Box(modifier = Modifier.weight(1f)) {
                        AppTextField(
                            value = areaSqFt,
                            onValueChange = { if (it.all(Char::isDigit)) areaSqFt = it },
                            label = "Area (Sq Ft)",
                            placeholder = "450",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                    }
                    Box(modifier = Modifier.weight(1f)) {
                        AppTextField(
                            value = bedrooms,
                            onValueChange = { if (it.all(Char::isDigit)) bedrooms = it },
                            label = "Bedrooms",
                            placeholder = "1",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                    }
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text("Air Conditioning (AC)", color = TextPrimary)
                    Switch(checked = hasAc, onCheckedChange = { hasAc = it })
                }

                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Box(modifier = Modifier.weight(1f)) {
                        AppTextField(
                            value = monthlyRent,
                            onValueChange = { if (it.all(Char::isDigit)) monthlyRent = it },
                            label = "Monthly Rent (₹)",
                            placeholder = "12000",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                    }
                    Box(modifier = Modifier.weight(1f)) {
                        AppTextField(
                            value = securityDeposit,
                            onValueChange = { if (it.all(Char::isDigit)) securityDeposit = it },
                            label = "Deposit (₹)",
                            placeholder = "24000",
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                        )
                    }
                }

                AppTextField(
                    value = leaseDuration,
                    onValueChange = { if (it.all(Char::isDigit)) leaseDuration = it },
                    label = "Lease Duration (Months)",
                    placeholder = "11",
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                )

                AppTextField(
                    value = description,
                    onValueChange = { description = it },
                    label = "Description",
                    placeholder = "Describe the room, distance to campus, and house rules...",
                    singleLine = false,
                    maxLines = 4
                )

                Text("Amenities", style = MaterialTheme.typography.labelLarge, color = TextPrimary)
                Row(
                    modifier = Modifier.horizontalScroll(rememberScrollState()),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    amenityOptions.forEach { amenity ->
                        FilterChip(
                            selected = amenity in selectedAmenities,
                            onClick = {
                                selectedAmenities = if (amenity in selectedAmenities) {
                                    selectedAmenities - amenity
                                } else {
                                    selectedAmenities + amenity
                                }
                            },
                            label = { Text(amenity) }
                        )
                    }
                }

                OutlinedButton(
                    onClick = { photoPicker.launch("image/*") },
                    shape = RoundedCornerShape(12.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Text(
                        if (selectedImageUrls.isNotEmpty()) "${selectedImageUrls.size} photo(s) attached (tap to add more, max 5)"
                        else "Select Room Photos from Gallery (up to 5)"
                    )
                }

                Spacer(modifier = Modifier.height(8.dp))

                PrimaryButton(
                    text = "Run AI Check & Publish Live",
                    isLoading = uiState.isSubmitting,
                    onClick = {
                        viewModel.submitListing(
                            title = title,
                            city = city,
                            locality = locality,
                            roomType = roomType,
                            areaSqFt = areaSqFt.toIntOrNull() ?: 450,
                            bedrooms = bedrooms.toIntOrNull() ?: 1,
                            hasAc = hasAc,
                            monthlyRentINR = monthlyRent.toDoubleOrNull() ?: 0.0,
                            securityDepositINR = securityDeposit.toDoubleOrNull() ?: 0.0,
                            leaseDurationMonths = leaseDuration.toIntOrNull() ?: 11,
                            description = description,
                            amenities = selectedAmenities.toList(),
                            imageUrls = selectedImageUrls,
                            onSuccess = onNavigateBack
                        )
                    }
                )
            }
        }
    }
}
