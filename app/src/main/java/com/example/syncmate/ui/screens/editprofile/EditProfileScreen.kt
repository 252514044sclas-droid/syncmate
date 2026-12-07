package com.example.syncmate.ui.screens.editprofile

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.util.Base64
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import coil.compose.AsyncImage
import com.example.syncmate.ui.components.AppHeader
import com.example.syncmate.ui.components.AppTextField
import com.example.syncmate.ui.components.ErrorMessage
import com.example.syncmate.ui.components.PrimaryButton
import com.example.syncmate.ui.theme.IndigoPrimary
import com.example.syncmate.ui.theme.SlateBackground
import com.example.syncmate.ui.theme.TextPrimary
import com.example.syncmate.ui.theme.TextSecondary
import com.example.syncmate.viewmodel.AuthViewModel
import java.io.ByteArrayOutputStream

@Composable
fun EditProfileScreen(
    authViewModel: AuthViewModel,
    onNavigateBack: () -> Unit
) {
    val uiState by authViewModel.uiState.collectAsStateWithLifecycle()
    val user = uiState.user

    val context = LocalContext.current
    var name by remember { mutableStateOf(user?.name ?: "") }
    var university by remember { mutableStateOf(user?.university ?: "") }
    var bio by remember { mutableStateOf(user?.bio ?: "") }
    var maxBudgetStr by remember { mutableStateOf(user?.maxBudget?.toInt()?.toString() ?: "15000") }
    var profilePictureUrl by remember { mutableStateOf(user?.profilePictureUrl ?: "") }

    val imagePickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.GetContent()
    ) { uri: Uri? ->
        if (uri != null) {
            try {
                val inputStream = context.contentResolver.openInputStream(uri)
                val original = inputStream?.use { BitmapFactory.decodeStream(it) }
                if (original != null) {
                    val size = minOf(original.width, original.height)
                    val xOffset = (original.width - size) / 2
                    val yOffset = (original.height - size) / 2
                    val cropped = Bitmap.createBitmap(original, xOffset, yOffset, size, size)
                    val scaled = Bitmap.createScaledBitmap(cropped, 256, 256, true)
                    val out = ByteArrayOutputStream()
                    scaled.compress(Bitmap.CompressFormat.JPEG, 80, out)
                    val base64 = Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP)
                    profilePictureUrl = "data:image/jpeg;base64,$base64"
                }
            } catch (_: Exception) {
                // Ignore malformed image selection
            }
        }
    }

    LaunchedEffect(user) {
        if (user != null) {
            name = user.name
            university = user.university
            bio = user.bio
            maxBudgetStr = user.maxBudget.toInt().toString()
            profilePictureUrl = user.profilePictureUrl ?: ""
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(SlateBackground)
            .safeDrawingPadding()
    ) {
        AppHeader(
            title = "Edit Profile",
            onBackClick = onNavigateBack
        )

        Column(
            modifier = Modifier
                .fillMaxSize()
                .imePadding()
                .verticalScroll(rememberScrollState())
                .padding(20.dp)
        ) {
            Text(
                text = "Update Student Info",
                style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold,
                color = TextPrimary
            )

            Text(
                text = "Update your verified student profile information visible to other subletters.",
                style = MaterialTheme.typography.bodyMedium,
                color = TextSecondary,
                modifier = Modifier.padding(top = 4.dp, bottom = 16.dp)
            )

            if (uiState.profileSaveError != null) {
                ErrorMessage(
                    message = uiState.profileSaveError!!,
                    modifier = Modifier.padding(bottom = 16.dp)
                )
            }

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 20.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                Box(
                    modifier = Modifier
                        .size(76.dp)
                        .clip(CircleShape)
                        .background(IndigoPrimary.copy(alpha = 0.1f))
                        .border(1.5.dp, IndigoPrimary.copy(alpha = 0.25f), CircleShape)
                        .clickable { imagePickerLauncher.launch("image/*") },
                    contentAlignment = Alignment.Center
                ) {
                    if (profilePictureUrl.isNotBlank()) {
                        AsyncImage(
                            model = profilePictureUrl,
                            contentDescription = "Profile Picture",
                            modifier = Modifier.fillMaxSize(),
                            contentScale = ContentScale.Crop
                        )
                    } else {
                        Icon(
                            imageVector = Icons.Default.Person,
                            contentDescription = "Default Avatar",
                            tint = IndigoPrimary,
                            modifier = Modifier.size(36.dp)
                        )
                    }
                }
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        OutlinedButton(onClick = { imagePickerLauncher.launch("image/*") }) {
                            Text(if (profilePictureUrl.isNotBlank()) "Change Photo" else "Upload Photo")
                        }
                        if (profilePictureUrl.isNotBlank()) {
                            TextButton(onClick = { profilePictureUrl = "" }) {
                                Text("Remove")
                            }
                        }
                    }
                    Text(
                        text = "Synced across your Android app and web profile.",
                        style = MaterialTheme.typography.bodySmall,
                        color = TextSecondary
                    )
                }
            }

            AppTextField(
                value = name,
                onValueChange = { name = it },
                label = "Full Name",
                placeholder = "Enter your full name"
            )

            Spacer(modifier = Modifier.height(14.dp))

            AppTextField(
                value = university,
                onValueChange = { university = it },
                label = "University / College",
                placeholder = "Enter your college or university"
            )

            Spacer(modifier = Modifier.height(14.dp))

            AppTextField(
                value = maxBudgetStr,
                onValueChange = { text ->
                    if (text.length <= 6 && text.all { char -> char.isDigit() }) {
                        maxBudgetStr = text
                    }
                },
                label = "Max Monthly Budget in INR (₹)",
                placeholder = "15000",
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
            )

            Spacer(modifier = Modifier.height(14.dp))

            AppTextField(
                value = bio,
                onValueChange = { bio = it },
                label = "Student Bio",
                placeholder = "Share a short bio about yourself and your study interests...",
                singleLine = false,
                maxLines = 4
            )

            Spacer(modifier = Modifier.height(28.dp))

            PrimaryButton(
                text = "Save Profile",
                isLoading = uiState.isProfileSaving,
                onClick = {
                    val parsedBudget = maxBudgetStr.toDoubleOrNull() ?: (user?.maxBudget ?: 15000.0)
                    authViewModel.updateProfile(
                        name = name,
                        university = university,
                        bio = bio,
                        maxBudget = parsedBudget,
                        profilePictureUrl = profilePictureUrl,
                        onSuccess = {
                            onNavigateBack()
                        }
                    )
                }
            )

            Spacer(modifier = Modifier.height(16.dp))
        }
    }
}
