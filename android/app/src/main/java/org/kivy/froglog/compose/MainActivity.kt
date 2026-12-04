package org.kivy.froglog.compose

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject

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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun FrogLogApp() {
    val scope = rememberCoroutineScope()
    var home by remember { mutableStateOf<HomeData?>(null) }
    var card by remember { mutableStateOf<ReviewCard?>(null) }
    var busy by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }

    suspend fun loadHome(): HomeData = withContext(Dispatchers.IO) {
        parseHome(PythonBridge.home())
    }

    fun startReview(deckId: String) {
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
    } else {
        HomeScreen(
            home = home,
            busy = busy,
            onStartAll = { startReview("__all__") },
            onDeck = { id -> startReview(id) },
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun HomeScreen(
    home: HomeData?,
    busy: Boolean,
    onStartAll: () -> Unit,
    onDeck: (String) -> Unit,
) {
    Scaffold(
        containerColor = MaterialTheme.colorScheme.background,
        topBar = {
            TopAppBar(
                title = { Text("蛙记", fontWeight = FontWeight.Bold) },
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
                    modifier = Modifier.fillMaxWidth().clickable { onDeck(deck.id) },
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
                            Text(
                                card.front,
                                fontSize = 20.sp,
                                lineHeight = 28.sp,
                                color = MaterialTheme.colorScheme.onSurface,
                            )
                            if (card.type == "qa" && card.revealed) {
                                Spacer(Modifier.height(14.dp))
                                androidx.compose.material3.HorizontalDivider(
                                    color = MaterialTheme.colorScheme.outline
                                )
                                Spacer(Modifier.height(14.dp))
                                Text(
                                    card.back,
                                    fontSize = 17.sp,
                                    lineHeight = 25.sp,
                                    color = MaterialTheme.colorScheme.onSurface,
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
