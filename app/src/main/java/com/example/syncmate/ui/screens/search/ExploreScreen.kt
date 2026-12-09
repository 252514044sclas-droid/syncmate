package com.example.syncmate.ui.screens.search

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Bookmark
import androidx.compose.material.icons.filled.BookmarkBorder
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Verified
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import coil.compose.AsyncImage
import com.example.syncmate.data.model.PropertyListing
import com.example.syncmate.ui.components.AmbientLiveBackground
import com.example.syncmate.ui.theme.*
import com.example.syncmate.viewmodel.ExploreViewModel

@Composable
fun ExploreScreen(
    exploreViewModel: ExploreViewModel,
    onListingClick: (String) -> Unit,
    onPostSubletClick: () -> Unit
) {
    val uiState by exploreViewModel.uiState.collectAsStateWithLifecycle()
    val roomTypes = listOf("All", "Shared PG", "Private Room", "Studio", "1BHK", "2BHK")
    val budgets = listOf(
        "Any" to null,
        "Under ₹10k" to 10000.0,
        "₹10k–₹20k" to 20000.0,
        "₹20k–₹30k" to 30000.0
    )

    AmbientLiveBackground(modifier = Modifier.fillMaxSize().background(SlateBackground)) {
        Scaffold(
            containerColor = Color.Transparent,
            floatingActionButton = {
                ExtendedFloatingActionButton(
                    onClick = onPostSubletClick,
                    containerColor = IndigoPrimary,
                    contentColor = Color.White,
                    icon = { Icon(Icons.Default.Add, contentDescription = null) },
                    text = { Text("Post Sublet", fontWeight = FontWeight.SemiBold) }
                )
            }
        ) { padding ->
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
                contentPadding = PaddingValues(top = 16.dp, bottom = 96.dp)
            ) {
                item {
                    Text(
                        text = "Explore Student Housing",
                        style = MaterialTheme.typography.headlineSmall,
                        fontWeight = FontWeight.Bold,
                        color = TextPrimary
                    )
                    Text(
                        text = "Zero-brokerage, AI-screened rooms & sublets",
                        style = MaterialTheme.typography.bodySmall,
                        color = TextSecondary
                    )
                }

                item {
                    OutlinedTextField(
                        value = uiState.searchQuery,
                        onValueChange = { exploreViewModel.updateSearchQuery(it) },
                        placeholder = { Text("Search locality, city, university, or title...") },
                        leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
                        singleLine = true,
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    )
                }

                item {
                    Row(
                        modifier = Modifier.horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        roomTypes.forEach { type ->
                            FilterChip(
                                selected = uiState.selectedRoomType == type,
                                onClick = { exploreViewModel.selectRoomType(type) },
                                label = { Text(type) }
                            )
                        }
                    }
                }

                item {
                    Row(
                        modifier = Modifier.horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        budgets.forEach { (label, value) ->
                            FilterChip(
                                selected = uiState.maxBudgetINR == value,
                                onClick = { exploreViewModel.selectMaxBudget(value) },
                                label = { Text(label) }
                            )
                        }
                        FilterChip(
                            selected = uiState.verifiedSafeOnly,
                            onClick = { exploreViewModel.toggleVerifiedSafeOnly() },
                            label = { Text("Verified & Safe Only") }
                        )
                    }
                }

                if (uiState.isLoading) {
                    item {
                        Box(
                            modifier = Modifier.fillMaxWidth().padding(32.dp),
                            contentAlignment = Alignment.Center
                        ) {
                            CircularProgressIndicator(color = IndigoPrimary)
                        }
                    }
                } else if (uiState.filteredListings.isEmpty()) {
                    item {
                        Card(
                            modifier = Modifier.fillMaxWidth(),
                            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
                        ) {
                            Column(
                                modifier = Modifier.padding(24.dp),
                                horizontalAlignment = Alignment.CenterHorizontally
                            ) {
                                Text(
                                    text = "No matching active listings",
                                    style = MaterialTheme.typography.titleMedium,
                                    fontWeight = FontWeight.SemiBold,
                                    color = TextPrimary
                                )
                                Spacer(modifier = Modifier.height(6.dp))
                                Text(
                                    text = "Try adjusting your filters or post a verified student sublet.",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = TextSecondary
                                )
                            }
                        }
                    }
                } else {
                    items(uiState.filteredListings, key = { it.listingId }) { listing ->
                        PropertyMarketplaceCard(
                            listing = listing,
                            isSaved = listing.listingId in uiState.savedIds,
                            onClick = { onListingClick(listing.listingId) },
                            onToggleSave = { exploreViewModel.toggleSave(listing.listingId) }
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun PropertyMarketplaceCard(
    listing: PropertyListing,
    isSaved: Boolean,
    onClick: () -> Unit,
    onToggleSave: () -> Unit
) {
    val fairDiff = listing.monthlyRentINR - listing.aiFairRentINR
    val priceTag = when {
        listing.aiFairRentINR <= 0 -> "AI Screened"
        fairDiff <= 500 -> "Fair Price (AI Est ₹${listing.aiFairRentINR.toInt()})"
        else -> "Above AI Est (₹${listing.aiFairRentINR.toInt()})"
    }

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(16.dp))
            .clickable(onClick = onClick),
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column {
            Box(modifier = Modifier.fillMaxWidth().height(170.dp)) {
                AsyncImage(
                    model = listing.imageUrls.firstOrNull()
                        ?: "https://commons.wikimedia.org/wiki/Special:FilePath/Hostel_accomodation_at_NCR.jpg",
                    contentDescription = listing.title,
                    contentScale = ContentScale.Crop,
                    modifier = Modifier.fillMaxSize()
                )
                IconButton(
                    onClick = onToggleSave,
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(8.dp)
                        .background(Color.Black.copy(alpha = 0.45f), RoundedCornerShape(50))
                ) {
                    Icon(
                        imageVector = if (isSaved) Icons.Default.Bookmark else Icons.Default.BookmarkBorder,
                        contentDescription = "Save",
                        tint = Color.White
                    )
                }
                Row(
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(10.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Surface(
                        color = EmeraldSuccess.copy(alpha = 0.9f),
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        Text(
                            text = "Risk ${listing.scamRiskScore}%",
                            color = Color.White,
                            style = MaterialTheme.typography.labelSmall,
                            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                        )
                    }
                    if (listing.isVerifiedOwner) {
                        Surface(
                            color = Color.Black.copy(alpha = 0.72f),
                            shape = RoundedCornerShape(8.dp)
                        ) {
                            Row(
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(4.dp)
                            ) {
                                Icon(
                                    Icons.Default.Verified,
                                    contentDescription = null,
                                    tint = EmeraldSuccess,
                                    modifier = Modifier.size(12.dp)
                                )
                                Text(
                                    text = "Zero-Brokerage • Verified",
                                    color = Color.White,
                                    style = MaterialTheme.typography.labelSmall
                                )
                            }
                        }
                    }
                }
            }

            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = listing.title,
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = TextPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f)
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    Text(
                        text = "₹${listing.monthlyRentINR.toInt()}/mo",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = IndigoPrimary
                    )
                }

                Text(
                    text = "${listing.locality}, ${listing.city} • ${listing.roomType} • ${listing.areaSqFt} sq.ft",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary
                )

                Text(
                    text = "$priceTag • ${listing.aiVerdict}",
                    style = MaterialTheme.typography.labelSmall,
                    fontWeight = FontWeight.Medium,
                    color = if (listing.scamRiskScore < 35) EmeraldSuccess else MaterialTheme.colorScheme.error
                )
            }
        }
    }
}
