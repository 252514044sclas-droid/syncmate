package com.example.syncmate.ui.screens.loading

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Calculate
import androidx.compose.material.icons.filled.Description
import androidx.compose.material.icons.filled.HomeWork
import androidx.compose.material.icons.filled.People
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.example.syncmate.ui.components.AmbientLiveBackground
import com.example.syncmate.ui.theme.SlateCard
import com.example.syncmate.ui.theme.TextPrimary
import com.example.syncmate.ui.theme.TextSecondary
import kotlinx.coroutines.delay

private data class StartupBeat(
    val hero: String,
    val title: String,
    val subtitle: String,
    val status: String,
    val colors: List<Color>,
    val fontFamily: FontFamily,
    val italic: Boolean = false,
    val icon: ImageVector
)

private val STARTUP_BEATS = listOf(
    StartupBeat(
        hero = "DISCOVER YOUR SPACE",
        title = "Find Housing",
        subtitle = "Explore Sublets",
        status = "Scanning verified campus sublets...",
        colors = listOf(Color(0xFF67E8F9), Color(0xFF38BDF8), Color(0xFF818CF8)),
        fontFamily = FontFamily.SansSerif,
        icon = Icons.Default.HomeWork
    ),
    StartupBeat(
        hero = "SYNC YOUR VIBE",
        title = "Roommates",
        subtitle = "Match Rhythm",
        status = "Syncing roommate compatibility graph...",
        colors = listOf(Color(0xFF6EE7B7), Color(0xFF2DD4BF), Color(0xFF22D3EE)),
        fontFamily = FontFamily.Monospace,
        icon = Icons.Default.People
    ),
    StartupBeat(
        hero = "DECODE FAIR RENT",
        title = "Fair Rent",
        subtitle = "ML Estimator",
        status = "Calibrating Fair Rent ML regressor...",
        colors = listOf(Color(0xFFF0ABFC), Color(0xFFF472B6), Color(0xFFFB7185)),
        fontFamily = FontFamily.Serif,
        italic = true,
        icon = Icons.Default.Calculate
    ),
    StartupBeat(
        hero = "AUDIT EVERY CLAUSE",
        title = "Contract Guard",
        subtitle = "Lease Legal Scan",
        status = "Arming 5-model lease clause auditor...",
        colors = listOf(Color(0xFFFDE68A), Color(0xFFFBBF24), Color(0xFFFB7185)),
        fontFamily = FontFamily.SansSerif,
        icon = Icons.Default.Description
    ),
    StartupBeat(
        hero = "WELCOME TO SYNCMATE",
        title = "Verified Access",
        subtitle = "All Systems Live",
        status = "Launching your workspace...",
        colors = listOf(Color(0xFF67E8F9), Color(0xFFE5D5C0), Color(0xFF34D399)),
        fontFamily = FontFamily.SansSerif,
        icon = Icons.Default.HomeWork
    )
)

@Composable
fun LoadingScreen(
    onLoadingComplete: () -> Unit
) {
    var beatIdx by remember { mutableIntStateOf(0) }
    val progressAnim = remember { Animatable(0.08f) }
    val splashScale = remember { Animatable(0.3f) }
    val splashAlpha = remember { Animatable(0.75f) }

    val infinite = rememberInfiniteTransition(label = "SplashOrbit")
    val orbitAngle by infinite.animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 2000, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "OrbitAngle"
    )

    LaunchedEffect(Unit) {
        for (i in 0 until STARTUP_BEATS.size) {
            beatIdx = i
            splashScale.snapTo(0.25f)
            splashAlpha.snapTo(0.7f)
            progressAnim.animateTo(
                targetValue = ((i + 1).toFloat() / STARTUP_BEATS.size.toFloat()),
                animationSpec = tween(durationMillis = 760, easing = LinearEasing)
            )
            delay(80)
        }
        onLoadingComplete()
    }

    LaunchedEffect(beatIdx) {
        splashScale.animateTo(2.4f, animationSpec = tween(720))
    }
    LaunchedEffect(beatIdx) {
        splashAlpha.animateTo(0f, animationSpec = tween(720))
    }

    val current = STARTUP_BEATS[beatIdx]
    val darkTheme = true
    val cardSurface = if (darkTheme) Color(0xFF141414) else Color(0xFFFAF7F2)
    val cardTitleColor = if (darkTheme) Color(0xFFFAF7F2) else Color(0xFF121212)
    val cardSubColor = if (darkTheme) Color(0xFFA89F94) else Color(0xFF5E574F)
    val heroColors = if (darkTheme) {
        current.colors
    } else {
        listOf(Color(0xFF0284C7), Color(0xFF4F46E5), Color(0xFF059669))
    }

    AmbientLiveBackground(darkTheme = true) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .safeDrawingPadding(),
            contentAlignment = Alignment.Center
        ) {
            // Expanding multicolor shockwave splash
            Canvas(
                modifier = Modifier
                    .size(220.dp)
                    .graphicsLayer {
                        scaleX = splashScale.value
                        scaleY = splashScale.value
                        alpha = splashAlpha.value
                    }
            ) {
                drawCircle(
                    brush = Brush.radialGradient(
                        colors = listOf(current.colors.first().copy(alpha = 0.55f), Color.Transparent)
                    )
                )
            }

            Column(
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 24.dp)
            ) {
                // Orbital Reactor Emblem
                Box(
                    modifier = Modifier.size(108.dp),
                    contentAlignment = Alignment.Center
                ) {
                    Canvas(
                        modifier = Modifier
                            .fillMaxSize()
                            .graphicsLayer { rotationZ = orbitAngle }
                    ) {
                        drawArc(
                            brush = Brush.sweepGradient(current.colors),
                            startAngle = 0f,
                            sweepAngle = 240f,
                            useCenter = false,
                            style = Stroke(width = 3.dp.toPx(), cap = StrokeCap.Round)
                        )
                    }
                    Box(
                        modifier = Modifier
                            .size(64.dp)
                            .clip(CircleShape)
                            .background(cardSurface.copy(alpha = 0.95f))
                            .border(1.5.dp, heroColors.first().copy(alpha = 0.7f), CircleShape),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = current.icon,
                            contentDescription = "SyncMate",
                            tint = heroColors.first(),
                            modifier = Modifier.size(32.dp)
                        )
                    }
                }

                Spacer(modifier = Modifier.height(24.dp))

                // Bouncy Spring Kinetic Typography
                AnimatedContent(
                    targetState = beatIdx,
                    transitionSpec = {
                        (scaleIn(
                            initialScale = if (targetState % 2 == 0) 0.5f else 1.5f,
                            animationSpec = spring(
                                dampingRatio = Spring.DampingRatioMediumBouncy,
                                stiffness = Spring.StiffnessLow
                            )
                        ) + fadeIn(tween(260))) togetherWith (scaleOut(targetScale = 0.85f) + fadeOut(tween(180)))
                    },
                    label = "HeroBeat"
                ) { idx ->
                    val beat = STARTUP_BEATS[idx]
                    val beatColors = if (darkTheme) beat.colors else heroColors
                    Text(
                        text = beat.hero,
                        textAlign = TextAlign.Center,
                        style = TextStyle(
                            brush = Brush.linearGradient(beatColors),
                            fontSize = 30.sp,
                            fontWeight = FontWeight.Black,
                            fontFamily = beat.fontFamily,
                            fontStyle = if (beat.italic) FontStyle.Italic else FontStyle.Normal
                        )
                    )
                }

                Spacer(modifier = Modifier.height(8.dp))

                Text(
                    text = current.status,
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    textAlign = TextAlign.Center
                )

                Spacer(modifier = Modifier.height(24.dp))

                // 4 Core Feature Pills synchronized with beats
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    STARTUP_BEATS.take(4).forEachIndexed { idx, feat ->
                        val isActive = idx == beatIdx || beatIdx == 4
                        val pillScale by animateFloatAsState(
                            targetValue = if (isActive) 1.05f else 0.94f,
                            animationSpec = spring(dampingRatio = Spring.DampingRatioMediumBouncy),
                            label = "PillScale$idx"
                        )
                        Column(
                            modifier = Modifier
                                .weight(1f)
                                .graphicsLayer {
                                    scaleX = pillScale
                                    scaleY = pillScale
                                    alpha = if (isActive) 1f else 0.55f
                                }
                                .clip(RoundedCornerShape(14.dp))
                                .background(cardSurface.copy(alpha = if (isActive) 0.96f else 0.82f))
                                .border(
                                    if (isActive) 1.5.dp else 1.dp,
                                    if (isActive) heroColors.first() else cardSubColor.copy(alpha = 0.25f),
                                    RoundedCornerShape(14.dp)
                                )
                                .padding(10.dp),
                            horizontalAlignment = Alignment.Start
                        ) {
                            Icon(
                                imageVector = feat.icon,
                                contentDescription = null,
                                tint = if (isActive) heroColors.first() else cardSubColor,
                                modifier = Modifier.size(16.dp)
                            )
                            Spacer(modifier = Modifier.height(4.dp))
                            Text(
                                text = feat.title,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold,
                                color = cardTitleColor,
                                maxLines = 1
                            )
                            Text(
                                text = feat.subtitle,
                                fontSize = 9.sp,
                                color = cardSubColor,
                                maxLines = 1
                            )
                        }
                    }
                }

                Spacer(modifier = Modifier.height(24.dp))

                // Multicolor Progress Bar
                Box(
                    modifier = Modifier
                        .fillMaxWidth(0.68f)
                        .height(6.dp)
                        .clip(CircleShape)
                        .background(cardSubColor.copy(alpha = 0.2f))
                ) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(progressAnim.value)
                            .height(6.dp)
                            .clip(CircleShape)
                            .background(Brush.horizontalGradient(heroColors))
                    )
                }
            }
        }
    }
}
