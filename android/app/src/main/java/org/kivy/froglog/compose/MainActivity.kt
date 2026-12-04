package org.kivy.froglog.compose

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.ClickableText
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

private val Lagoon = lightColorScheme(
    primary = Color(0xFF0F7C86),
    onPrimary = Color.White,
    primaryContainer = Color(0xFFD2E9E8),
    onPrimaryContainer = Color(0xFF0A5F67),
    background = Color(0xFFEAF4F2),
    onBackground = Color(0xFF203534),
    surface = Color(0xFFF7FCFA),
    onSurface = Color(0xFF203534),
    surfaceVariant = Color(0xFFD8E8E5),
    onSurfaceVariant = Color(0xFF617F7D),
    outline = Color(0xFFCBDDD9),
    error = Color(0xFFB3261E),
)

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val context = applicationContext
        val initError = runCatching { PythonBridge.init(context) }.exceptionOrNull()
        setContent {
            MaterialTheme(colorScheme = Lagoon) {
                if (initError != null) {
                    ErrorScreen(initError.message ?: initError.toString()) {
                        recreate()
                    }
                } else {
                    FrogLogApp()
                }
            }
        }
    }
}

private sealed interface AppScreen {
    data object Home : AppScreen
    data object Library : AppScreen
    data object Search : AppScreen
    data object Settings : AppScreen
    data object Journey : AppScreen
    data object Insights : AppScreen
    data object Backup : AppScreen
    data object Sync : AppScreen
    data object Trash : AppScreen
    data class Deck(val deckId: String) : AppScreen
    data class Editor(val cardId: String, val deckId: String) : AppScreen
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun FrogLogApp() {
    val scope = rememberCoroutineScope()
    var home by remember { mutableStateOf<HomeData?>(null) }
    var card by remember { mutableStateOf<ReviewCard?>(null) }
    var screen by remember { mutableStateOf<AppScreen>(AppScreen.Home) }
    var reviewBack by remember { mutableStateOf<AppScreen>(AppScreen.Home) }
    var busy by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    suspend fun loadHome(): HomeData = withContext(Dispatchers.IO) {
        parseHome(PythonBridge.home())
    }

    fun startReview(deckId: String, back: AppScreen = screen) {
        reviewBack = back
        scope.launch {
            busy = true
            error = null
            try {
                card = withContext(Dispatchers.IO) { parseCard(PythonBridge.start(deckId)) }
            } catch (t: Throwable) {
                error = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    fun act(block: () -> JSONObject) {
        scope.launch {
            busy = true
            error = null
            try {
                card = withContext(Dispatchers.IO) { parseCard(block()) }
            } catch (t: Throwable) {
                error = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    LaunchedEffect(Unit) {
        try {
            home = loadHome()
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    if (error != null) {
        ErrorScreen(error!!) {
            scope.launch {
                busy = true
                error = null
                try {
                    home = loadHome()
                } catch (t: Throwable) {
                    error = t.message ?: t.toString()
                } finally {
                    busy = false
                }
            }
        }
        return
    }

    val review = card
    if (review != null) {
        ReviewScreen(
            card = review,
            busy = busy,
            onBack = {
                card = null
                screen = reviewBack
                scope.launch {
                    busy = true
                    try {
                        home = loadHome()
                    } catch (_: Throwable) {
                    } finally {
                        busy = false
                    }
                }
            },
            onReveal = { act { PythonBridge.reveal() } },
            onPick = { idx -> act { PythonBridge.pick(idx) } },
            onSubmit = { act { PythonBridge.submit() } },
            onRate = { rating ->
                act {
                    val next = PythonBridge.rate(rating)
                    next
                }
            },
            onRestart = { act { PythonBridge.restart() } },
        )
        return
    }

    when (val s = screen) {
        AppScreen.Home -> HomeScreen(
            home = home,
            busy = busy,
            onStartAll = { startReview("__all__", AppScreen.Home) },
            onOpenLibrary = { screen = AppScreen.Library },
            onOpenSearch = { screen = AppScreen.Search },
            onOpenSettings = { screen = AppScreen.Settings },
            onOpenJourney = { screen = AppScreen.Journey },
            onOpenDeck = { id -> screen = AppScreen.Deck(id) },
        )
        AppScreen.Library -> LibraryScreen(
            home = home,
            onBack = { screen = AppScreen.Home },
            onOpenDeck = { id -> screen = AppScreen.Deck(id) },
        )
        AppScreen.Search -> SearchScreen(
            onBack = { screen = AppScreen.Home },
            onEdit = { cardId, deckId -> screen = AppScreen.Editor(cardId, deckId) },
        )
        AppScreen.Settings -> SettingsScreen(
            onBack = { screen = AppScreen.Home },
            onOpenBackup = { screen = AppScreen.Backup },
            onOpenSync = { screen = AppScreen.Sync },
            onOpenTrash = { screen = AppScreen.Trash },
        )
        AppScreen.Backup -> BackupScreen(
            onBack = { screen = AppScreen.Settings },
        )
        AppScreen.Sync -> SyncScreen(
            onBack = { screen = AppScreen.Settings },
        )
        AppScreen.Trash -> TrashScreen(
            onBack = { screen = AppScreen.Settings },
        )
        AppScreen.Journey -> JourneyScreen(
            onBack = { screen = AppScreen.Home },
            onOpenInsights = { screen = AppScreen.Insights },
        )
        AppScreen.Insights -> InsightsScreen(
            onBack = { screen = AppScreen.Journey },
        )
        is AppScreen.Deck -> DeckScreen(
            deckId = s.deckId,
            onBack = { screen = AppScreen.Library },
            onReview = { startReview(s.deckId, s) },
            onEdit = { cardId -> screen = AppScreen.Editor(cardId, s.deckId) },
        )
        is AppScreen.Editor -> EditorScreen(
            cardId = s.cardId,
            onBack = { screen = AppScreen.Deck(s.deckId) },
            onSaved = { screen = AppScreen.Deck(s.deckId) },
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun HomeScreen(
    home: HomeData?,
    busy: Boolean,
    onStartAll: () -> Unit,
    onOpenLibrary: () -> Unit,
    onOpenSearch: () -> Unit,
    onOpenSettings: () -> Unit,
    onOpenJourney: () -> Unit,
    onOpenDeck: (String) -> Unit,
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("蛙记", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(
                        onClick = onOpenSettings,
                        colors = ButtonDefaults.textButtonColors(contentColor = Color.White),
                    ) {
                        Text("⚙", fontSize = 20.sp)
                    }
                },
                actions = {
                    TextButton(
                        onClick = onOpenJourney,
                        colors = ButtonDefaults.textButtonColors(contentColor = Color.White),
                    ) {
                        Text("征途")
                    }
                    TextButton(
                        onClick = onOpenSearch,
                        colors = ButtonDefaults.textButtonColors(contentColor = Color.White),
                    ) {
                        Text("搜索")
                    }
                    TextButton(
                        onClick = onOpenLibrary,
                        colors = ButtonDefaults.textButtonColors(contentColor = Color.White),
                    ) {
                        Text("记忆库")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primary,
                    titleContentColor = Color.White,
                ),
            )
        },
    ) { padding ->
        if (home == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return@Scaffold
        }
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Column {
                    Text(
                        "今天也把青蛙喂饱吧",
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onBackground,
                    )
                    Spacer(Modifier.height(4.dp))
                    Text(
                        home.todayLine,
                        fontSize = 13.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
            item {
                Surface(
                    color = MaterialTheme.colorScheme.primary,
                    shape = RoundedCornerShape(24.dp),
                    modifier = Modifier.fillMaxWidth(),
                ) {
                    Column(Modifier.padding(20.dp)) {
                        Text("待复习", color = Color(0xFFD2E9E8), fontSize = 14.sp)
                        Row(verticalAlignment = Alignment.Bottom) {
                            Text(
                                "${home.due}",
                                color = Color.White,
                                fontSize = 54.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Spacer(Modifier.width(8.dp))
                            Text(
                                "张",
                                color = Color(0xFFD2E9E8),
                                fontSize = 16.sp,
                                modifier = Modifier.padding(bottom = 12.dp),
                            )
                        }
                        Text(
                            "${home.total} 张卡片 · 按自己的节奏来",
                            color = Color(0xFFD2E9E8),
                            fontSize = 13.sp,
                        )
                        Spacer(Modifier.height(14.dp))
                        Button(
                            onClick = onStartAll,
                            colors = ButtonDefaults.buttonColors(
                                containerColor = Color.White,
                                contentColor = MaterialTheme.colorScheme.primary,
                            ),
                            shape = RoundedCornerShape(14.dp),
                        ) {
                            Text("开始复习", fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
            item {
                Spacer(Modifier.height(4.dp))
                Text(
                    "卡包",
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                    color = MaterialTheme.colorScheme.onBackground,
                )
            }
            items(home.decks) { deck ->
                Surface(
                    color = MaterialTheme.colorScheme.surface,
                    shape = RoundedCornerShape(18.dp),
                    border = androidx.compose.foundation.BorderStroke(
                        1.dp, MaterialTheme.colorScheme.outline
                    ),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenDeck(deck.id) },
                ) {
                    Row(
                        Modifier.padding(horizontal = 16.dp, vertical = 14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Surface(
                            color = MaterialTheme.colorScheme.primaryContainer,
                            shape = RoundedCornerShape(12.dp),
                            modifier = Modifier.size(40.dp),
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                Text("✦", color = MaterialTheme.colorScheme.primary)
                            }
                        }
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(
                                deck.name,
                                fontSize = 15.sp,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.onSurface,
                            )
                            Text(
                                "${deck.total} 张 · 待复习 ${deck.due}",
                                fontSize = 12.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        Text("›", fontSize = 24.sp, color = MaterialTheme.colorScheme.outline)
                    }
                }
            }
            item {
                Text(
                    "Compose 预览版 · 数据来自 Python core",
                    fontSize = 11.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center,
                    modifier = Modifier.fillMaxWidth().padding(vertical = 12.dp),
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ReviewScreen(
    card: ReviewCard,
    busy: Boolean,
    onBack: () -> Unit,
    onReveal: () -> Unit,
    onPick: (Int) -> Unit,
    onSubmit: () -> Unit,
    onRate: (Int) -> Unit,
    onRestart: () -> Unit,
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Column {
                        Text(
                            card.deckName.ifBlank { "复习" },
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Bold,
                        )
                        if (card.progress.isNotBlank()) {
                            Text(card.progress, fontSize = 12.sp)
                        }
                    }
                },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            Column(
                Modifier
                    .weight(1f)
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 18.dp, vertical = 8.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                if (card.finished) {
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(22.dp),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(
                            Modifier.padding(28.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                        ) {
                            Text("本轮完成 🎉", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                            Spacer(Modifier.height(14.dp))
                            Button(onClick = onRestart) { Text("再来一轮") }
                        }
                    }
                } else {
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(22.dp),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp, MaterialTheme.colorScheme.outline
                        ),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(Modifier.padding(20.dp)) {
                            ClozeText(
                                text = card.front,
                                baseStyle = TextStyle(
                                    fontSize = 20.sp,
                                    lineHeight = 28.sp,
                                    color = MaterialTheme.colorScheme.onSurface,
                                ),
                                revealAll = card.revealed,
                            )
                            if (card.type == "qa" && card.revealed) {
                                Spacer(Modifier.height(14.dp))
                                androidx.compose.material3.HorizontalDivider(
                                    color = MaterialTheme.colorScheme.outline
                                )
                                Spacer(Modifier.height(14.dp))
                                ClozeText(
                                    text = card.back,
                                    baseStyle = TextStyle(
                                        fontSize = 17.sp,
                                        lineHeight = 25.sp,
                                        color = MaterialTheme.colorScheme.onSurface,
                                    ),
                                    revealAll = true,
                                )
                            }
                        }
                    }

                    card.options.forEachIndexed { index, option ->
                        val selected = card.selected.contains(index)
                        val correct = card.answer.contains(index)
                        val bg = when {
                            card.submitted && correct -> Color(0xFFDDF1E3)
                            card.submitted && selected -> Color(0xFFF7DDE4)
                            selected -> MaterialTheme.colorScheme.primaryContainer
                            else -> MaterialTheme.colorScheme.surface
                        }
                        val border = if (selected || (card.submitted && correct)) {
                            MaterialTheme.colorScheme.primary
                        } else {
                            MaterialTheme.colorScheme.outline
                        }
                        Surface(
                            color = bg,
                            shape = RoundedCornerShape(14.dp),
                            border = androidx.compose.foundation.BorderStroke(1.dp, border),
                            modifier = Modifier.fillMaxWidth().clickable(
                                enabled = !card.submitted
                            ) { onPick(index) },
                        ) {
                            Text(
                                "${index + 1}. $option",
                                fontSize = 15.sp,
                                lineHeight = 22.sp,
                                modifier = Modifier.padding(14.dp),
                            )
                        }
                    }

                    if (card.submitted && card.analysis.isNotBlank()) {
                        Text(
                            card.analysis,
                            fontSize = 13.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            lineHeight = 20.sp,
                        )
                    }
                }
            }

            Surface(
                color = MaterialTheme.colorScheme.surface,
                shadowElevation = 4.dp,
                modifier = Modifier.fillMaxWidth(),
            ) {
                Box(Modifier.padding(12.dp)) {
                    when {
                        card.finished -> Unit
                        !card.canRate -> Button(
                            onClick = {
                                if (card.type == "multi" || card.type == "single") onSubmit()
                                else onReveal()
                            },
                            enabled = !busy,
                            modifier = Modifier.fillMaxWidth().height(48.dp),
                            shape = RoundedCornerShape(14.dp),
                        ) {
                            Text(
                                if (card.type == "multi" || card.type == "single") "提交答案"
                                else "显示答案",
                                fontWeight = FontWeight.Bold,
                            )
                        }
                        else -> Row(
                            Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            val labels = listOf("重来", "困难", "记住", "轻松")
                            val colors = listOf(
                                Color(0xFFC96B5A),
                                Color(0xFFC79A4B),
                                Color(0xFF4E9B84),
                                Color(0xFF2F7F9E),
                            )
                            labels.forEachIndexed { i, label ->
                                Button(
                                    onClick = { onRate(i) },
                                    enabled = !busy,
                                    colors = ButtonDefaults.buttonColors(
                                        containerColor = colors[i],
                                        contentColor = Color.White,
                                    ),
                                    shape = RoundedCornerShape(12.dp),
                                    contentPadding = PaddingValues(
                                        horizontal = 4.dp, vertical = 12.dp
                                    ),
                                    modifier = Modifier.weight(1f).height(48.dp),
                                ) {
                                    Text(label, fontSize = 14.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SearchScreen(
    onBack: () -> Unit,
    onEdit: (String, String) -> Unit,
) {
    var query by remember { mutableStateOf("") }
    var results by remember { mutableStateOf<List<SearchHit>>(emptyList()) }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(query) {
        if (query.isBlank()) {
            results = emptyList()
            busy = false
            return@LaunchedEffect
        }
        delay(250)
        busy = true
        error = null
        try {
            results = withContext(Dispatchers.IO) {
                parseSearch(PythonBridge.search(query))
            }
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("搜索", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        Column(Modifier.fillMaxSize().padding(padding).padding(16.dp)) {
            OutlinedTextField(
                value = query,
                onValueChange = { query = it },
                singleLine = true,
                placeholder = { Text("搜索问题、答案、卡组") },
                modifier = Modifier.fillMaxWidth(),
            )
            Spacer(Modifier.height(10.dp))
            if (busy) {
                CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
            }
            if (error != null) {
                Text(error!!, color = MaterialTheme.colorScheme.error, fontSize = 13.sp)
            }
            LazyColumn(
                modifier = Modifier.fillMaxWidth().weight(1f),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                if (!busy && query.isNotBlank() && results.isEmpty() && error == null) {
                    item {
                        Text(
                            "没有找到匹配的卡片",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 13.sp,
                        )
                    }
                }
                items(results) { hit ->
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(14.dp),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp, MaterialTheme.colorScheme.outline
                        ),
                        modifier = Modifier.fillMaxWidth().clickable {
                            onEdit(hit.id, hit.deckId)
                        },
                    ) {
                        Column(Modifier.padding(14.dp)) {
                            Text(
                                hit.front.replace("[[", "").replace("]]", "")
                                    .ifBlank { "（空白卡片）" },
                                fontSize = 14.sp,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                            )
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "${hit.deckName} · ${hit.group}",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun InsightsScreen(onBack: () -> Unit) {
    var data by remember { mutableStateOf<InsightsData?>(null) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        try {
            data = withContext(Dispatchers.IO) {
                parseInsights(PythonBridge.insights())
            }
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("洞察", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        val d = data
        if (d == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                if (error != null) Text(error!!, color = MaterialTheme.colorScheme.error)
                else CircularProgressIndicator()
            }
            return@Scaffold
        }
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("六维状态", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(18.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(14.dp)) {
                    RadarChart(d.radar)
                    d.radar.chunked(3).forEach { row ->
                        Row(Modifier.fillMaxWidth()) {
                            row.forEach { item ->
                                Text(
                                    "${item.label} ${item.value}",
                                    fontSize = 11.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    textAlign = TextAlign.Center,
                                    modifier = Modifier.weight(1f),
                                )
                            }
                        }
                    }
                }
            }

            Text("题型准确率", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(18.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    d.byType.forEach { t ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text(
                                t.label,
                                fontSize = 12.sp,
                                modifier = Modifier.width(64.dp),
                            )
                            Box(
                                Modifier
                                    .weight(1f)
                                    .height(8.dp)
                                    .background(
                                        MaterialTheme.colorScheme.primaryContainer,
                                        RoundedCornerShape(4.dp),
                                    )
                            ) {
                                if (t.value > 0) {
                                    Box(
                                        Modifier
                                            .fillMaxWidth(t.value / 100f)
                                            .fillMaxHeight()
                                            .background(
                                                MaterialTheme.colorScheme.primary,
                                                RoundedCornerShape(4.dp),
                                            )
                                    )
                                }
                            }
                            Text(
                                "${t.value}%",
                                fontSize = 12.sp,
                                textAlign = TextAlign.End,
                                modifier = Modifier.width(42.dp),
                            )
                        }
                    }
                }
            }

            Text("${d.month} 月活跃", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(18.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(12.dp)) {
                    val max = maxOf(1, d.monthCells.filterNotNull().maxOfOrNull { it.count } ?: 1)
                    d.monthCells.chunked(7).forEach { row ->
                        Row(
                            Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(4.dp),
                        ) {
                            row.forEach { cell ->
                                val count = cell?.count ?: 0
                                val alpha = if (count <= 0) 0.05f
                                else 0.15f + 0.75f * (count.toFloat() / max)
                                Box(
                                    Modifier
                                        .weight(1f)
                                        .aspectRatio(1f)
                                        .background(
                                            MaterialTheme.colorScheme.primary.copy(alpha = alpha),
                                            RoundedCornerShape(5.dp),
                                        )
                                )
                            }
                            repeat(7 - row.size) {
                                Spacer(Modifier.weight(1f))
                            }
                        }
                        Spacer(Modifier.height(4.dp))
                    }
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                StatChip("准确率", "${d.accuracy}%", Modifier.weight(1f))
                StatChip("连续", "${d.streak} 天", Modifier.weight(1f))
                StatChip("活跃", "${d.activeDays} 天", Modifier.weight(1f))
            }
            Text(
                "共 ${d.reviewCount} 次复习",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun RadarChart(items: List<RadarItem>) {
    val primary = MaterialTheme.colorScheme.primary
    val outline = MaterialTheme.colorScheme.outline
    Canvas(Modifier.fillMaxWidth().height(230.dp)) {
        if (items.size < 3) return@Canvas
        val cx = size.width / 2
        val cy = size.height / 2
        val radius = min(size.width, size.height) / 2 - 18.dp.toPx()
        val n = items.size
        fun point(i: Int, scale: Float): Offset {
            val angle = -PI / 2 + i * 2 * PI / n
            return Offset(
                (cx + cos(angle) * radius * scale).toFloat(),
                (cy + sin(angle) * radius * scale).toFloat(),
            )
        }
        for (level in listOf(0.33f, 0.66f, 1f)) {
            val path = Path()
            for (i in 0 until n) {
                val p = point(i, level)
                if (i == 0) path.moveTo(p.x, p.y) else path.lineTo(p.x, p.y)
            }
            path.close()
            drawPath(path, color = outline.copy(alpha = 0.55f), style = Stroke(1.dp.toPx()))
        }
        for (i in 0 until n) {
            drawLine(
                color = outline.copy(alpha = 0.55f),
                start = Offset(cx, cy),
                end = point(i, 1f),
                strokeWidth = 1.dp.toPx(),
            )
        }
        val data = Path()
        items.forEachIndexed { i, item ->
            val p = point(i, (item.value.coerceIn(0, 100) / 100f))
            if (i == 0) data.moveTo(p.x, p.y) else data.lineTo(p.x, p.y)
        }
        data.close()
        drawPath(data, color = primary.copy(alpha = 0.18f))
        drawPath(data, color = primary, style = Stroke(2.dp.toPx()))
        items.forEachIndexed { i, item ->
            drawCircle(
                color = primary,
                radius = 4.dp.toPx(),
                center = point(i, (item.value.coerceIn(0, 100) / 100f)),
            )
        }
    }
}

private fun fmtDuration(ms: Long): String {
    val total = (ms.coerceAtLeast(0) / 1000).toInt()
    val m = total / 60
    val s = total % 60
    return "%02d:%02d".format(m, s)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun JourneyScreen(onBack: () -> Unit, onOpenInsights: () -> Unit) {
    val scope = rememberCoroutineScope()
    var data by remember { mutableStateOf<JourneyData?>(null) }
    var busy by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    suspend fun load(): JourneyData = withContext(Dispatchers.IO) {
        parseJourney(PythonBridge.journey())
    }

    LaunchedEffect(Unit) {
        try {
            data = load()
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    LaunchedEffect(data?.quest?.running) {
        if (data?.quest?.running == true) {
            while (true) {
                delay(1000)
                try {
                    val next = load()
                    data = next
                    if (!next.quest.running) break
                } catch (_: Throwable) {
                    break
                }
            }
        }
    }

    fun act(block: () -> JSONObject) {
        scope.launch {
            busy = true
            error = null
            try {
                data = withContext(Dispatchers.IO) { parseJourney(block()) }
            } catch (t: Throwable) {
                error = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("征途", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        val d = data
        if (d == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                if (busy) CircularProgressIndicator()
                else Text(error ?: "没有数据", color = MaterialTheme.colorScheme.error)
            }
            return@Scaffold
        }
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Surface(
                color = MaterialTheme.colorScheme.primary,
                shape = RoundedCornerShape(22.dp),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(18.dp)) {
                    Text("今日专注", color = Color(0xFFD2E9E8), fontSize = 13.sp)
                    Spacer(Modifier.height(4.dp))
                    when {
                        d.quest.state == "done" -> {
                            Text(
                                "完成 🎉",
                                color = Color.White,
                                fontSize = 30.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Text(
                                "奖励 +${d.quest.rewardXp} XP · +${d.quest.rewardGold} 金币",
                                color = Color(0xFFD2E9E8),
                                fontSize = 13.sp,
                            )
                            Spacer(Modifier.height(10.dp))
                            Button(
                                onClick = {
                                    act {
                                        PythonBridge.questReset()
                                        PythonBridge.questStart(25)
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = Color.White,
                                    contentColor = MaterialTheme.colorScheme.primary,
                                ),
                            ) { Text("再来一个") }
                        }
                        d.quest.state == "idle" -> {
                            Text(
                                "${d.quest.mins} 分钟",
                                color = Color.White,
                                fontSize = 28.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Text(
                                "领取后开始计时，专注完成就能吃青蛙。",
                                color = Color(0xFFD2E9E8),
                                fontSize = 13.sp,
                            )
                            Spacer(Modifier.height(10.dp))
                            Button(
                                onClick = { act { PythonBridge.questStart(d.quest.mins) } },
                                colors = ButtonDefaults.buttonColors(
                                    containerColor = Color.White,
                                    contentColor = MaterialTheme.colorScheme.primary,
                                ),
                            ) { Text("领取并开始") }
                        }
                        else -> {
                            Text(
                                fmtDuration(d.quest.leftMs),
                                color = Color.White,
                                fontSize = 42.sp,
                                fontWeight = FontWeight.Bold,
                            )
                            Text(
                                if (d.quest.running) "正在专注 · 已用 ${fmtDuration(d.quest.elapsedMs)}"
                                else "已暂停 · 已用 ${fmtDuration(d.quest.elapsedMs)}",
                                color = Color(0xFFD2E9E8),
                                fontSize = 13.sp,
                            )
                            Spacer(Modifier.height(8.dp))
                            if (d.quest.canComplete) {
                                Button(
                                    onClick = { act { PythonBridge.questComplete() } },
                                    colors = ButtonDefaults.buttonColors(
                                        containerColor = Color.White,
                                        contentColor = MaterialTheme.colorScheme.primary,
                                    ),
                                ) { Text("完成任务") }
                            } else if (d.quest.running) {
                                Button(
                                    onClick = { act { PythonBridge.questPause() } },
                                    colors = ButtonDefaults.buttonColors(
                                        containerColor = Color(0x33FFFFFF),
                                        contentColor = Color.White,
                                    ),
                                ) { Text("暂停") }
                            } else {
                                Button(
                                    onClick = { act { PythonBridge.questStart(d.quest.mins) } },
                                    colors = ButtonDefaults.buttonColors(
                                        containerColor = Color.White,
                                        contentColor = MaterialTheme.colorScheme.primary,
                                    ),
                                ) { Text("继续") }
                            }
                        }
                    }
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                StatChip("青蛙", "${d.frogs}", Modifier.weight(1f))
                StatChip("等级", "Lv.${d.level}", Modifier.weight(1f))
                StatChip("连续", "${d.streak} 天", Modifier.weight(1f))
                StatChip("准确率", "${d.accuracy}%", Modifier.weight(1f))
            }

            Text("最近 7 天", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(18.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(14.dp)) {
                    val max = maxOf(60, d.week.maxOfOrNull { it.mins } ?: 0)
                    Row(
                        Modifier.fillMaxWidth().height(110.dp),
                        verticalAlignment = Alignment.Bottom,
                        horizontalArrangement = Arrangement.SpaceAround,
                    ) {
                        d.week.forEach { day ->
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Bottom,
                                modifier = Modifier.weight(1f).height(110.dp),
                            ) {
                                Spacer(Modifier.weight(1f))
                                val h = if (day.mins <= 0) 3
                                else maxOf(6, (day.mins.toFloat() / max * 82).toInt())
                                Box(
                                    Modifier
                                        .width(20.dp)
                                        .height(h.dp)
                                        .background(
                                            if (day.today) MaterialTheme.colorScheme.primary
                                            else MaterialTheme.colorScheme.primaryContainer,
                                            RoundedCornerShape(8.dp),
                                        )
                                )
                                Spacer(Modifier.height(5.dp))
                                Text(
                                    day.label,
                                    fontSize = 11.sp,
                                    color = if (day.today) MaterialTheme.colorScheme.primary
                                    else MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                        }
                    }
                    Text(
                        "本周 ${d.weekTotal} 分钟 · 今日 ${d.todayNew} 新 / ${d.todayRev} 复习",
                        fontSize = 12.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
            if (error != null) {
                Text(error!!, color = MaterialTheme.colorScheme.error, fontSize = 13.sp)
            }
            OutlinedButton(
                onClick = onOpenInsights,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("查看洞察", fontWeight = FontWeight.Bold)
            }
            Text(
                "月热力、洞察雷达、勋章/怪物还在迁移中。",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun StatChip(label: String, value: String, modifier: Modifier = Modifier) {
    Surface(
        color = MaterialTheme.colorScheme.surface,
        shape = RoundedCornerShape(14.dp),
        border = androidx.compose.foundation.BorderStroke(
            1.dp, MaterialTheme.colorScheme.outline
        ),
        modifier = modifier,
    ) {
        Column(Modifier.padding(10.dp)) {
            Text(label, fontSize = 11.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Text(value, fontSize = 15.sp, fontWeight = FontWeight.Bold)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun TrashScreen(onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    var data by remember { mutableStateOf<TrashList?>(null) }
    var busy by remember { mutableStateOf(true) }
    var message by remember { mutableStateOf<String?>(null) }
    var purgeItem by remember { mutableStateOf<TrashItem?>(null) }
    var confirmClear by remember { mutableStateOf(false) }

    suspend fun reload() {
        data = withContext(Dispatchers.IO) { parseTrash(PythonBridge.trashList()) }
    }

    LaunchedEffect(Unit) {
        try {
            reload()
        } catch (t: Throwable) {
            message = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    fun restore(item: TrashItem) {
        scope.launch {
            busy = true
            message = null
            try {
                val r = withContext(Dispatchers.IO) { PythonBridge.trashRestore(item.id) }
                message = r.optString("message")
                r.optJSONObject("data")?.let { data = parseTrash(it) }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    fun purge(item: TrashItem) {
        scope.launch {
            busy = true
            message = null
            try {
                val r = withContext(Dispatchers.IO) { PythonBridge.trashPurge(item.id) }
                message = r.optString("message")
                r.optJSONObject("data")?.let { data = parseTrash(it) }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
                purgeItem = null
            }
        }
    }

    fun clear() {
        scope.launch {
            busy = true
            message = null
            try {
                val r = withContext(Dispatchers.IO) { PythonBridge.trashClear() }
                message = r.optString("message")
                r.optJSONObject("data")?.let { data = parseTrash(it) }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
                confirmClear = false
            }
        }
    }

    purgeItem?.let { item ->
        AlertDialog(
            onDismissRequest = { purgeItem = null },
            title = { Text("彻底删除") },
            text = { Text("「${item.title}」删除后无法恢复，确定？") },
            confirmButton = { TextButton(onClick = { purge(item) }) { Text("删除") } },
            dismissButton = { TextButton(onClick = { purgeItem = null }) { Text("取消") } },
        )
    }
    if (confirmClear) {
        AlertDialog(
            onDismissRequest = { confirmClear = false },
            title = { Text("清空回收站") },
            text = { Text("回收站里的内容将全部彻底删除，无法恢复。") },
            confirmButton = { TextButton(onClick = { clear() }) { Text("清空") } },
            dismissButton = { TextButton(onClick = { confirmClear = false }) { Text("取消") } },
        )
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("回收站", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        val d = data
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Button(
                onClick = { confirmClear = true },
                enabled = d != null && d.count > 0 && !busy,
                colors = ButtonDefaults.buttonColors(
                    containerColor = Color(0xFFB3261E),
                    contentColor = Color.White,
                ),
                modifier = Modifier.fillMaxWidth().height(44.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("清空回收站（${d?.count ?: 0}）")
            }
            if (message != null) {
                Text(message!!, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (d == null) {
                Box(Modifier.fillMaxWidth().padding(20.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else if (d.items.isEmpty()) {
                Text(
                    "回收站是空的",
                    fontSize = 13.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            } else {
                d.items.forEach { item ->
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(14.dp),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp, MaterialTheme.colorScheme.outline
                        ),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(Modifier.padding(12.dp)) {
                            Text(
                                item.title.ifBlank { "（无标题）" },
                                fontSize = 14.sp,
                                fontWeight = FontWeight.Bold,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                            )
                            Text(
                                "${item.kind} · ${item.sub}",
                                fontSize = 11.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                TextButton(onClick = { restore(item) }, enabled = !busy) {
                                    Text("恢复")
                                }
                                TextButton(onClick = { purgeItem = item }, enabled = !busy) {
                                    Text("彻底删除")
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SyncScreen(onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    var provider by remember { mutableStateOf("lan") }
    var lanUrl by remember { mutableStateOf("") }
    var lanToken by remember { mutableStateOf("") }
    var davUrl by remember { mutableStateOf("") }
    var davUser by remember { mutableStateOf("") }
    var davPassword by remember { mutableStateOf("") }
    var s3Endpoint by remember { mutableStateOf("") }
    var s3Region by remember { mutableStateOf("us-east-1") }
    var s3Bucket by remember { mutableStateOf("") }
    var s3Key by remember { mutableStateOf("flocard/state.json") }
    var s3Access by remember { mutableStateOf("") }
    var s3Secret by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }
    var conflict by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        try {
            val cfg = withContext(Dispatchers.IO) { PythonBridge.syncGet() }
            provider = cfg.optString("provider", "lan")
            cfg.optJSONObject("lan")?.let {
                lanUrl = it.optString("url")
                lanToken = it.optString("token")
            }
            cfg.optJSONObject("webdav")?.let {
                davUrl = it.optString("url")
                davUser = it.optString("user")
                davPassword = it.optString("password")
            }
            cfg.optJSONObject("s3")?.let {
                s3Endpoint = it.optString("endpoint")
                s3Region = it.optString("region", "us-east-1")
                s3Bucket = it.optString("bucket")
                s3Key = it.optString("key", "flocard/state.json")
                s3Access = it.optString("access")
                s3Secret = it.optString("secret")
            }
        } catch (t: Throwable) {
            message = t.message ?: t.toString()
        }
    }

    fun configJson(): String {
        val cfg = JSONObject().put("provider", provider)
        cfg.put("lan", JSONObject().put("url", lanUrl).put("token", lanToken))
        cfg.put(
            "webdav",
            JSONObject().put("url", davUrl).put("user", davUser).put("password", davPassword)
        )
        cfg.put(
            "s3",
            JSONObject()
                .put("endpoint", s3Endpoint)
                .put("region", s3Region)
                .put("bucket", s3Bucket)
                .put("key", s3Key)
                .put("access", s3Access)
                .put("secret", s3Secret)
                .put("path_style", true)
        )
        return cfg.toString()
    }

    fun saveConfig() {
        scope.launch {
            busy = true
            message = null
            try {
                withContext(Dispatchers.IO) { PythonBridge.syncSave(configJson()) }
                message = "配置已保存"
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    fun check() {
        scope.launch {
            busy = true
            message = null
            conflict = false
            try {
                val r = withContext(Dispatchers.IO) { PythonBridge.syncPlan() }
                message = if (r.optBoolean("ok")) {
                    "计划：${r.optString("action")} · 本地 ${r.optInt("localCards")} 张 / 云端 ${r.optInt("remoteCards")} 张"
                } else {
                    r.optString("message")
                }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    fun sync(mode: String) {
        scope.launch {
            busy = true
            message = null
            conflict = false
            try {
                val r = withContext(Dispatchers.IO) { PythonBridge.syncDo(mode) }
                message = r.optString("message")
                conflict = r.optBoolean("conflict")
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("同步", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("lan" to "局域网", "webdav" to "坚果云", "s3" to "S3").forEach { (id, label) ->
                    val on = provider == id
                    Surface(
                        color = if (on) MaterialTheme.colorScheme.primaryContainer
                        else MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(12.dp),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp,
                            if (on) MaterialTheme.colorScheme.primary
                            else MaterialTheme.colorScheme.outline,
                        ),
                        modifier = Modifier.weight(1f).clickable { provider = id },
                    ) {
                        Text(
                            label,
                            fontSize = 13.sp,
                            textAlign = TextAlign.Center,
                            color = if (on) MaterialTheme.colorScheme.primary
                            else MaterialTheme.colorScheme.onSurfaceVariant,
                            modifier = Modifier.fillMaxWidth().padding(vertical = 10.dp),
                        )
                    }
                }
            }

            when (provider) {
                "lan" -> {
                    SyncField("局域网地址", lanUrl, { lanUrl = it }, "http://192.168.1.2:8765")
                    SyncField("Token", lanToken, { lanToken = it }, "可留空")
                }
                "webdav" -> {
                    SyncField("WebDAV 地址", davUrl, { davUrl = it }, "https://dav.jianguoyun.com/dav/")
                    SyncField("账号", davUser, { davUser = it }, "邮箱")
                    SyncField("应用密码", davPassword, { davPassword = it }, "不是登录密码")
                }
                else -> {
                    SyncField("Endpoint", s3Endpoint, { s3Endpoint = it }, "https://...")
                    SyncField("Region", s3Region, { s3Region = it }, "us-east-1")
                    SyncField("Bucket", s3Bucket, { s3Bucket = it }, "bucket")
                    SyncField("Key", s3Key, { s3Key = it }, "flocard/state.json")
                    SyncField("Access Key", s3Access, { s3Access = it }, "AK")
                    SyncField("Secret Key", s3Secret, { s3Secret = it }, "SK")
                }
            }

            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = { saveConfig() },
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                ) { Text("保存配置") }
                OutlinedButton(
                    onClick = { check() },
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                ) { Text("检查") }
            }
            Button(
                onClick = { sync("auto") },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("自动同步", fontWeight = FontWeight.Bold)
            }
            if (conflict) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        onClick = { sync("push") },
                        enabled = !busy,
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Color(0xFF4E9B84),
                            contentColor = Color.White,
                        ),
                    ) { Text("上传本地") }
                    Button(
                        onClick = { sync("pull") },
                        enabled = !busy,
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Color(0xFF2F7F9E),
                            contentColor = Color.White,
                        ),
                    ) { Text("下载云端") }
                }
            }
            if (message != null) {
                Text(
                    message!!,
                    fontSize = 13.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Text(
                "同步会整份上传/下载 state.json；首次使用请先保存配置并检查。",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
    }
}

@Composable
private fun SyncField(
    label: String,
    value: String,
    onChange: (String) -> Unit,
    placeholder: String,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onChange,
        label = { Text(label, fontSize = 12.sp) },
        placeholder = { Text(placeholder, fontSize = 12.sp) },
        singleLine = true,
        modifier = Modifier.fillMaxWidth(),
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BackupScreen(onBack: () -> Unit) {
    val scope = rememberCoroutineScope()
    var data by remember { mutableStateOf<BackupList?>(null) }
    var busy by remember { mutableStateOf(true) }
    var message by remember { mutableStateOf<String?>(null) }
    var confirmRestore by remember { mutableStateOf<BackupItem?>(null) }
    var confirmDelete by remember { mutableStateOf<BackupItem?>(null) }

    suspend fun reload() {
        data = withContext(Dispatchers.IO) {
            parseBackups(PythonBridge.backups())
        }
    }

    LaunchedEffect(Unit) {
        try {
            reload()
        } catch (t: Throwable) {
            message = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    val context = LocalContext.current
    val exportLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.CreateDocument("application/json")
    ) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            busy = true
            message = null
            try {
                val text = withContext(Dispatchers.IO) { PythonBridge.exportState() }
                withContext(Dispatchers.IO) {
                    context.contentResolver.openOutputStream(uri)?.use { out ->
                        out.write(text.toByteArray(Charsets.UTF_8))
                    }
                }
                message = "已导出数据文件"
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }
    val importLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            busy = true
            message = null
            try {
                val text = withContext(Dispatchers.IO) {
                    context.contentResolver.openInputStream(uri)?.bufferedReader()?.use { it.readText() }
                        ?: ""
                }
                val r = withContext(Dispatchers.IO) { PythonBridge.importState(text) }
                message = if (r.optBoolean("ok")) "已导入" else r.optString("message")
                if (r.optBoolean("ok")) reload()
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    fun doRestore(item: BackupItem) {
        scope.launch {
            busy = true
            message = null
            try {
                val r = withContext(Dispatchers.IO) {
                    PythonBridge.backupRestore(item.path)
                }
                val ok = r.optBoolean("ok")
                message = r.optString("message")
                if (ok) {
                    r.optJSONObject("data")?.let { data = parseBackups(it) }
                }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
                confirmRestore = null
            }
        }
    }

    fun doDelete(item: BackupItem) {
        scope.launch {
            busy = true
            message = null
            try {
                val r = withContext(Dispatchers.IO) {
                    PythonBridge.backupDelete(item.path)
                }
                message = r.optString("message")
                r.optJSONObject("data")?.let { data = parseBackups(it) }
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
                confirmDelete = null
            }
        }
    }

    confirmRestore?.let { item ->
        AlertDialog(
            onDismissRequest = { confirmRestore = null },
            title = { Text("恢复备份") },
            text = { Text("将用 ${item.label} 的 ${item.cards} 张卡片覆盖当前数据，恢复前会自动留一份快照。") },
            confirmButton = {
                TextButton(onClick = { doRestore(item) }) { Text("恢复") }
            },
            dismissButton = {
                TextButton(onClick = { confirmRestore = null }) { Text("取消") }
            },
        )
    }
    confirmDelete?.let { item ->
        AlertDialog(
            onDismissRequest = { confirmDelete = null },
            title = { Text("删除备份") },
            text = { Text("删除 ${item.label} 这份备份？") },
            confirmButton = {
                TextButton(onClick = { doDelete(item) }) { Text("删除") }
            },
            dismissButton = {
                TextButton(onClick = { confirmDelete = null }) { Text("取消") }
            },
        )
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("备份与恢复", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(
                    onClick = { exportLauncher.launch("froglog-state.json") },
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                ) { Text("导出数据") }
                OutlinedButton(
                    onClick = {
                        importLauncher.launch(arrayOf("application/json", "text/plain"))
                    },
                    enabled = !busy,
                    modifier = Modifier.weight(1f),
                ) { Text("导入数据") }
            }
            Button(
                onClick = {
                    scope.launch {
                        busy = true
                        message = null
                        try {
                            data = withContext(Dispatchers.IO) {
                                parseBackups(PythonBridge.backupCreate())
                            }
                            message = "已创建备份"
                        } catch (t: Throwable) {
                            message = t.message ?: t.toString()
                        } finally {
                            busy = false
                        }
                    }
                },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("创建备份", fontWeight = FontWeight.Bold)
            }
            if (message != null) {
                Text(
                    message!!,
                    fontSize = 13.sp,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
            val d = data
            if (d == null) {
                Box(Modifier.fillMaxWidth().padding(20.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else {
                Text(
                    "备份目录：${d.dir}",
                    fontSize = 10.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
                if (d.items.isEmpty()) {
                    Text(
                        "还没有备份，点上面创建一个。",
                        fontSize = 13.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                d.items.forEach { item ->
                    Surface(
                        color = MaterialTheme.colorScheme.surface,
                        shape = RoundedCornerShape(14.dp),
                        border = androidx.compose.foundation.BorderStroke(
                            1.dp, MaterialTheme.colorScheme.outline
                        ),
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Column(Modifier.padding(12.dp)) {
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text(
                                        item.label,
                                        fontSize = 14.sp,
                                        fontWeight = FontWeight.Bold,
                                    )
                                    Text(
                                        "${item.kind} · ${item.cards} 张 · ${item.sizeLabel}",
                                        fontSize = 11.sp,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                    )
                                    if (!item.ok && item.error.isNotBlank()) {
                                        Text(
                                            item.error,
                                            fontSize = 11.sp,
                                            color = MaterialTheme.colorScheme.error,
                                        )
                                    }
                                }
                                TextButton(
                                    onClick = { if (item.ok) confirmRestore = item },
                                    enabled = item.ok && !busy,
                                ) { Text("恢复") }
                                TextButton(
                                    onClick = { confirmDelete = item },
                                    enabled = !busy,
                                ) { Text("删除") }
                            }
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SettingsScreen(
    onBack: () -> Unit,
    onOpenBackup: () -> Unit,
    onOpenSync: () -> Unit,
    onOpenTrash: () -> Unit,
) {
    val scope = rememberCoroutineScope()
    var loaded by remember { mutableStateOf(false) }
    var newPerDay by remember { mutableStateOf(20) }
    var reviewPerDay by remember { mutableStateOf(200) }
    var easyDays by remember { mutableStateOf(List(7) { 1.0 }) }
    var themeName by remember { mutableStateOf("anki-lagoon") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(Unit) {
        try {
            val d = withContext(Dispatchers.IO) {
                parseSettings(PythonBridge.settings())
            }
            newPerDay = d.newPerDay
            reviewPerDay = d.reviewPerDay
            easyDays = d.easyDays
            themeName = d.theme
        } catch (t: Throwable) {
            message = t.message ?: t.toString()
        } finally {
            loaded = true
        }
    }

    fun save() {
        scope.launch {
            busy = true
            message = null
            try {
                val d = withContext(Dispatchers.IO) {
                    parseSettings(
                        PythonBridge.saveSettings(
                            newPerDay,
                            reviewPerDay,
                            easyDays.joinToString(","),
                        )
                    )
                }
                newPerDay = d.newPerDay
                reviewPerDay = d.reviewPerDay
                easyDays = d.easyDays
                themeName = d.theme
                message = "已保存"
            } catch (t: Throwable) {
                message = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("设置", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        if (!loaded) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return@Scaffold
        }
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Text("每日上限", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(16.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Stepper("新卡", newPerDay) { newPerDay = (newPerDay + it).coerceAtLeast(0) }
                    Stepper("复习", reviewPerDay) {
                        reviewPerDay = (reviewPerDay + it).coerceAtLeast(0)
                    }
                }
            }

            Text("轻松日", fontSize = 16.sp, fontWeight = FontWeight.Bold)
            Text(
                "正常=1.0 / 减少=0.5 / 最少=0.0，影响当天新卡与复习限额。",
                fontSize = 12.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Surface(
                color = MaterialTheme.colorScheme.surface,
                shape = RoundedCornerShape(16.dp),
                border = androidx.compose.foundation.BorderStroke(
                    1.dp, MaterialTheme.colorScheme.outline
                ),
                modifier = Modifier.fillMaxWidth(),
            ) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    val names = listOf("一", "二", "三", "四", "五", "六", "日")
                    easyDays.forEachIndexed { index, value ->
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            Text("周${names[index]}", fontSize = 13.sp, modifier = Modifier.width(38.dp))
                            listOf(
                                1.0 to "正常",
                                0.5 to "减少",
                                0.0 to "最少",
                            ).forEach { (v, label) ->
                                val on = value == v
                                Surface(
                                    color = if (on) MaterialTheme.colorScheme.primaryContainer
                                    else MaterialTheme.colorScheme.background,
                                    shape = RoundedCornerShape(10.dp),
                                    border = androidx.compose.foundation.BorderStroke(
                                        1.dp,
                                        if (on) MaterialTheme.colorScheme.primary
                                        else MaterialTheme.colorScheme.outline,
                                    ),
                                    modifier = Modifier.weight(1f).clickable {
                                        easyDays = easyDays.toMutableList().also { it[index] = v }
                                    },
                                ) {
                                    Text(
                                        label,
                                        fontSize = 12.sp,
                                        textAlign = TextAlign.Center,
                                        color = if (on) MaterialTheme.colorScheme.primary
                                        else MaterialTheme.colorScheme.onSurfaceVariant,
                                        modifier = Modifier.fillMaxWidth().padding(vertical = 8.dp),
                                    )
                                }
                            }
                        }
                    }
                }
            }

            Text("主题：$themeName", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            if (message != null) {
                Text(
                    message!!,
                    fontSize = 13.sp,
                    color = if (message == "已保存") MaterialTheme.colorScheme.primary
                    else MaterialTheme.colorScheme.error,
                )
            }
            Button(
                onClick = { save() },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth().height(48.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("保存", fontWeight = FontWeight.Bold)
            }
            OutlinedButton(
                onClick = onOpenBackup,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("备份与恢复")
            }
            OutlinedButton(
                onClick = onOpenSync,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("同步")
            }
            OutlinedButton(
                onClick = onOpenTrash,
                modifier = Modifier.fillMaxWidth().height(46.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("回收站")
            }
        }
    }
}

@Composable
private fun Stepper(label: String, value: Int, onChange: (Int) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(label, fontSize = 14.sp, modifier = Modifier.weight(1f))
        OutlinedButton(
            onClick = { onChange(-5) },
            modifier = Modifier.size(38.dp),
            contentPadding = PaddingValues(0.dp),
        ) { Text("−") }
        Text(
            "$value",
            fontSize = 16.sp,
            fontWeight = FontWeight.Bold,
            textAlign = TextAlign.Center,
            modifier = Modifier.width(56.dp),
        )
        OutlinedButton(
            onClick = { onChange(5) },
            modifier = Modifier.size(38.dp),
            contentPadding = PaddingValues(0.dp),
        ) { Text("+") }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun LibraryScreen(
    home: HomeData?,
    onBack: () -> Unit,
    onOpenDeck: (String) -> Unit,
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("记忆库", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        if (home == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return@Scaffold
        }
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(20.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            items(home.decks) { deck ->
                Surface(
                    color = MaterialTheme.colorScheme.surface,
                    shape = RoundedCornerShape(18.dp),
                    border = androidx.compose.foundation.BorderStroke(
                        1.dp, MaterialTheme.colorScheme.outline
                    ),
                    modifier = Modifier.fillMaxWidth().clickable { onOpenDeck(deck.id) },
                ) {
                    Row(
                        Modifier.padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Surface(
                            color = MaterialTheme.colorScheme.primaryContainer,
                            shape = RoundedCornerShape(14.dp),
                            modifier = Modifier.size(44.dp),
                        ) {
                            Box(contentAlignment = Alignment.Center) {
                                Text("▤", color = MaterialTheme.colorScheme.primary)
                            }
                        }
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(
                                deck.name,
                                fontSize = 16.sp,
                                fontWeight = FontWeight.Bold,
                                color = MaterialTheme.colorScheme.onSurface,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                            Text(
                                "${deck.total} 张卡片 · 待复习 ${deck.due}",
                                fontSize = 12.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                            )
                        }
                        Text("›", fontSize = 24.sp, color = MaterialTheme.colorScheme.outline)
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DeckScreen(
    deckId: String,
    onBack: () -> Unit,
    onReview: () -> Unit,
    onEdit: (String) -> Unit,
) {
    val scope = rememberCoroutineScope()
    var deck by remember { mutableStateOf<DeckBrowse?>(null) }
    var busy by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(deckId) {
        busy = true
        error = null
        try {
            deck = withContext(Dispatchers.IO) {
                parseBrowse(PythonBridge.browse(deckId))
            }
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    fun createCard() {
        scope.launch {
            busy = true
            error = null
            try {
                val group = deck?.groups?.firstOrNull()?.name ?: "未分组"
                val created = withContext(Dispatchers.IO) {
                    parseCardDetail(PythonBridge.cardCreate(deckId, group))
                }
                onEdit(created.id)
            } catch (t: Throwable) {
                error = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = {
                    Text(
                        deck?.name ?: "卡包",
                        fontWeight = FontWeight.Bold,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                actions = {
                    TextButton(onClick = onReview) { Text("复习") }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        if (busy && deck == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return@Scaffold
        }
        if (error != null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(error!!, color = MaterialTheme.colorScheme.error)
                    Spacer(Modifier.height(10.dp))
                    OutlinedButton(onClick = onBack) { Text("返回") }
                }
            }
            return@Scaffold
        }
        val d = deck
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(18.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            if (d == null || d.groups.isEmpty()) {
                item {
                    Text(
                        "这个卡包还没有卡片",
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        fontSize = 14.sp,
                    )
                }
            }
            if (d != null) {
                d.groups.forEach { group ->
                    item {
                        Text(
                            group.name,
                            fontSize = 14.sp,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.primary,
                            modifier = Modifier.padding(top = 10.dp, bottom = 2.dp),
                        )
                    }
                    items(group.cards) { c ->
                        Surface(
                            color = MaterialTheme.colorScheme.surface,
                            shape = RoundedCornerShape(14.dp),
                            border = androidx.compose.foundation.BorderStroke(
                                1.dp, MaterialTheme.colorScheme.outline
                            ),
                            modifier = Modifier.fillMaxWidth().clickable { onEdit(c.id) },
                        ) {
                            Row(
                                Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Text(
                                    c.front.ifBlank { "（空白卡片）" }.replace("[[", "").replace("]]", ""),
                                    fontSize = 14.sp,
                                    color = MaterialTheme.colorScheme.onSurface,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis,
                                    modifier = Modifier.weight(1f),
                                )
                                Spacer(Modifier.width(8.dp))
                                Text(
                                    if (c.type == "multi") "多选"
                                    else if (c.type == "single") "单选" else "问答",
                                    fontSize = 11.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                                )
                            }
                        }
                    }
                }
            }
            item {
                Button(
                    onClick = { createCard() },
                    enabled = !busy,
                    modifier = Modifier.fillMaxWidth().height(48.dp),
                    shape = RoundedCornerShape(14.dp),
                ) {
                    Text("＋ 新建卡片")
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun EditorScreen(
    cardId: String,
    onBack: () -> Unit,
    onSaved: () -> Unit,
) {
    val scope = rememberCoroutineScope()
    var detail by remember { mutableStateOf<CardDetail?>(null) }
    var q by remember { mutableStateOf(TextFieldValue("")) }
    var a by remember { mutableStateOf(TextFieldValue("")) }
    var busy by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }
    var confirmDelete by remember { mutableStateOf(false) }

    LaunchedEffect(cardId) {
        busy = true
        error = null
        try {
            val d = withContext(Dispatchers.IO) {
                parseCardDetail(PythonBridge.cardDetail(cardId))
            }
            detail = d
            q = TextFieldValue(d.q)
            a = TextFieldValue(d.a)
        } catch (t: Throwable) {
            error = t.message ?: t.toString()
        } finally {
            busy = false
        }
    }

    fun save() {
        scope.launch {
            busy = true
            error = null
            try {
                withContext(Dispatchers.IO) {
                    PythonBridge.cardSave(cardId, q.text, a.text)
                }
                onSaved()
            } catch (t: Throwable) {
                error = t.message ?: t.toString()
            } finally {
                busy = false
            }
        }
    }

    if (confirmDelete) {
        AlertDialog(
            onDismissRequest = { confirmDelete = false },
            title = { Text("删除卡片") },
            text = { Text("卡片会放进回收站，可以恢复。") },
            confirmButton = {
                TextButton(
                    onClick = {
                        scope.launch {
                            busy = true
                            try {
                                withContext(Dispatchers.IO) { PythonBridge.cardDelete(cardId) }
                                confirmDelete = false
                                onBack()
                            } catch (t: Throwable) {
                                error = t.message ?: t.toString()
                                confirmDelete = false
                            } finally {
                                busy = false
                            }
                        }
                    }
                ) { Text("删除") }
            },
            dismissButton = {
                TextButton(onClick = { confirmDelete = false }) { Text("取消") }
            },
        )
    }

    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("编辑卡片", fontWeight = FontWeight.Bold) },
                navigationIcon = {
                    TextButton(onClick = onBack) { Text("‹", fontSize = 30.sp) }
                },
                actions = {
                    TextButton(
                        onClick = { confirmDelete = true },
                        enabled = !busy,
                        colors = ButtonDefaults.textButtonColors(
                            contentColor = MaterialTheme.colorScheme.error,
                        ),
                    ) {
                        Text("删除")
                    }
                    TextButton(onClick = { save() }, enabled = !busy) {
                        Text("保存", fontWeight = FontWeight.Bold)
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.background,
                ),
            )
        },
    ) { padding ->
        if (busy && detail == null) {
            Box(Modifier.fillMaxSize().padding(padding), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
            return@Scaffold
        }
        Column(
            Modifier
                .fillMaxSize()
                .padding(padding)
                .verticalScroll(rememberScrollState())
                .padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            if (error != null) {
                Text(error!!, color = MaterialTheme.colorScheme.error, fontSize = 13.sp)
            }
            if (detail != null && detail!!.type != "qa") {
                Text(
                    "这张卡当前是 ${detail!!.type} 类型；Compose 编辑先只改问答文本，选项保留。",
                    fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }
            Text("问题", fontSize = 13.sp, fontWeight = FontWeight.Bold)
            ClozeField(
                value = q,
                onChange = { q = it },
                placeholder = "写问题；选中文字后点「挖空问题」",
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { q = wrapCloze(q) }) { Text("挖空问题") }
            }

            Text("答案", fontSize = 13.sp, fontWeight = FontWeight.Bold)
            ClozeField(
                value = a,
                onChange = { a = it },
                placeholder = "写答案；选中文字后点「挖空答案」",
            )
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = { a = wrapCloze(a) }) { Text("挖空答案") }
            }
            Text(
                "提示：[[文字]] 会保存成 <span class=\"cloze\">文字</span>，与旧版数据格式一致。",
                fontSize = 11.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(8.dp))
            Button(
                onClick = { save() },
                enabled = !busy,
                modifier = Modifier.fillMaxWidth().height(48.dp),
                shape = RoundedCornerShape(14.dp),
            ) {
                Text("保存", fontWeight = FontWeight.Bold)
            }
        }
    }
}

private fun wrapCloze(value: TextFieldValue): TextFieldValue {
    val start = value.selection.min
    val end = value.selection.max
    if (start == end) return value
    val picked = value.text.substring(start, end)
    if (picked.isBlank()) return value
    val text = value.text.replaceRange(start, end, "[[$picked]]")
    return value.copy(
        text = text,
        selection = TextRange(start, start + picked.length + 4),
    )
}

@Composable
private fun ClozeField(
    value: TextFieldValue,
    onChange: (TextFieldValue) -> Unit,
    placeholder: String,
) {
    BasicTextField(
        value = value,
        onValueChange = onChange,
        textStyle = TextStyle(
            fontSize = 17.sp,
            lineHeight = 26.sp,
            color = MaterialTheme.colorScheme.onSurface,
        ),
        cursorBrush = SolidColor(MaterialTheme.colorScheme.primary),
        modifier = Modifier
            .fillMaxWidth()
            .heightIn(min = 130.dp)
            .background(MaterialTheme.colorScheme.surface, RoundedCornerShape(14.dp))
            .padding(14.dp),
        decorationBox = { inner ->
            Box {
                if (value.text.isEmpty()) {
                    Text(
                        placeholder,
                        fontSize = 15.sp,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                inner()
            }
        },
    )
}

private data class ClozeSeg(val text: String, val cloze: Boolean)

private fun parseCloze(text: String): List<ClozeSeg> {
    val out = ArrayList<ClozeSeg>()
    var last = 0
    for (m in Regex("\\[\\[(.*?)]]", RegexOption.DOT_MATCHES_ALL).findAll(text)) {
        if (m.range.first > last) out.add(ClozeSeg(text.substring(last, m.range.first), false))
        out.add(ClozeSeg(m.groupValues[1], true))
        last = m.range.last + 1
    }
    if (last < text.length) out.add(ClozeSeg(text.substring(last), false))
    if (out.isEmpty()) out.add(ClozeSeg(text, false))
    return out
}

@Composable
private fun ClozeText(
    text: String,
    baseStyle: TextStyle,
    revealAll: Boolean,
) {
    val segments = remember(text) { parseCloze(text) }
    var revealed by remember(text) { mutableStateOf(setOf<Int>()) }
    val brand = MaterialTheme.colorScheme.primary
    val soft = MaterialTheme.colorScheme.primaryContainer
    val annotated = buildAnnotatedString {
        var index = 0
        segments.forEach { seg ->
            if (!seg.cloze) {
                append(seg.text)
            } else {
                if (revealAll || index in revealed) {
                    withStyle(SpanStyle(color = brand)) { append(seg.text) }
                } else {
                    pushStringAnnotation("cloze", index.toString())
                    withStyle(
                        SpanStyle(
                            color = brand,
                            background = soft,
                            textDecoration = TextDecoration.Underline,
                        )
                    ) {
                        append("_".repeat(minOf(8, maxOf(4, seg.text.length))))
                    }
                    pop()
                }
                index++
            }
        }
    }
    ClickableText(
        text = annotated,
        style = baseStyle,
        modifier = Modifier.fillMaxWidth(),
        onClick = { offset ->
            val hit = annotated.getStringAnnotations("cloze", offset, offset).firstOrNull()
            if (hit != null) {
                hit.item.toIntOrNull()?.let { idx ->
                    if (!revealAll) revealed = revealed + idx
                }
            }
        },
    )
}

@Composable
private fun ErrorScreen(message: String, onRetry: () -> Unit) {
    Column(
        Modifier.fillMaxSize().padding(28.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text("启动失败", fontSize = 20.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(10.dp))
        Text(
            message,
            fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
        )
        Spacer(Modifier.height(18.dp))
        OutlinedButton(onClick = onRetry) { Text("重试") }
    }
}
