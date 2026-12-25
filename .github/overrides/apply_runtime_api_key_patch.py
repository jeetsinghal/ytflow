#!/usr/bin/env python3
"""Add on-device InnerTube API-key configuration to the unpacked YtFlow project.

The patch is idempotent and fails loudly if the expected source layout changes.
"""
from pathlib import Path
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: apply_runtime_api_key_patch.py <YtFlow-Kotlin-project-dir>")

root = Path(sys.argv[1]).resolve()
main_file = root / "app/src/main/java/com/jeet/ytflow/MainActivity.kt"
client_file = root / "app/src/main/java/com/jeet/ytflow/data/InnerTubeClient.kt"
prefs_file = root / "app/src/main/java/com/jeet/ytflow/data/PreferenceStore.kt"

for path in (main_file, client_file, prefs_file):
    if not path.is_file():
        raise SystemExit(f"Expected project source file not found: {path}")

# PreferenceStore: save the key locally on the device.
s = prefs_file.read_text()
if "var innerTubeApiKey: String" not in s:
    anchor = "    var showDislikes: Boolean\n"
    if anchor not in s:
        raise SystemExit("PreferenceStore patch anchor not found")
    block = '''    /** Runtime InnerTube API key entered in app settings; stored only on-device. */
    var innerTubeApiKey: String
        get() = prefs.getString("innertube_api_key", "") ?: ""
        set(value) = prefs.edit().putString("innertube_api_key", value.trim()).apply()

'''
    s = s.replace(anchor, block + anchor, 1)
    prefs_file.write_text(s)

# InnerTubeClient: prefer the runtime key, falling back to the build-time Actions secret.
s = client_file.read_text()
if "private val apiKeyProvider" not in s:
    s = s.replace(
        "class InnerTubeClient {",
        "class InnerTubeClient(\n    private val apiKeyProvider: () -> String = { BuildConfig.INNERTUBE_API_KEY }\n) {",
        1,
    )
if "val key = apiKeyProvider()" not in s:
    s = s.replace(
        "        val key = BuildConfig.INNERTUBE_API_KEY\n",
        "        val key = apiKeyProvider().trim().ifBlank { BuildConfig.INNERTUBE_API_KEY.trim() }\n",
        1,
    )
if "suspend fun testConnection()" not in s:
    anchor = "    suspend fun search(query: String): List<Video> {\n"
    if anchor not in s:
        raise SystemExit("InnerTubeClient search() patch anchor not found")
    block = '''    /** Makes a lightweight search request to verify the configured InnerTube key. */
    suspend fun testConnection(): String {
        val payload = JsonObject().apply {
            add("context", context())
            addProperty("query", "Minecraft")
        }
        val response = post("search", payload)
        return if (response.has("responseContext")) {
            "Connected: YouTube InnerTube accepted the request."
        } else {
            "The server responded, but the expected InnerTube response was missing."
        }
    }

'''
    s = s.replace(anchor, block + anchor, 1)
client_file.write_text(s)

# MainActivity: expose a password-masked save-and-test field in Settings.
s = main_file.read_text()
if "import androidx.compose.ui.text.input.PasswordVisualTransformation" not in s:
    anchor = "import androidx.compose.ui.text.style.TextOverflow\n"
    if anchor not in s:
        raise SystemExit("MainActivity import patch anchor not found")
    s = s.replace(anchor, anchor + "import androidx.compose.ui.text.input.PasswordVisualTransformation\n", 1)
if "private val api by lazy" not in s:
    anchor = "    private val api = InnerTubeClient()\n"
    if anchor not in s:
        raise SystemExit("MainActivity API instance patch anchor not found")
    s = s.replace(
        anchor,
        '''    private val api by lazy {
        InnerTubeClient {
            preferences.innerTubeApiKey.ifBlank { BuildConfig.INNERTUBE_API_KEY }
        }
    }
''',
        1,
    )
if "var innerTubeApiKey by remember" not in s:
    anchor = "        var showDislikes by remember { mutableStateOf(preferences.showDislikes) }\n"
    if anchor not in s:
        raise SystemExit("MainActivity state patch anchor not found")
    s = s.replace(
        anchor,
        '''        var innerTubeApiKey by remember { mutableStateOf(preferences.innerTubeApiKey) }
        var apiKeyTestMessage by remember { mutableStateOf("") }
        var apiKeyTesting by remember { mutableStateOf(false) }
'''+anchor,
        1,
    )
old_status = '''                        Text("InnerTube API: ${if (BuildConfig.INNERTUBE_API_KEY.isBlank()) "Not configured" else "Configured"}", color = TextMuted)
'''
if "Paste your InnerTube API key" not in s:
    if old_status not in s:
        raise SystemExit("MainActivity InnerTube status patch anchor not found")
    new_status = '''                        val keyConfigured = innerTubeApiKey.isNotBlank() || BuildConfig.INNERTUBE_API_KEY.isNotBlank()
                        Text(
                            "InnerTube API: ${if (keyConfigured) "Key configured" else "API key required"}",
                            color = if (keyConfigured) Color(0xFF70D69B) else Color(0xFFFFC46B),
                            fontWeight = FontWeight.SemiBold
                        )
                        OutlinedTextField(
                            value = innerTubeApiKey,
                            onValueChange = { innerTubeApiKey = it },
                            modifier = Modifier.fillMaxWidth(),
                            singleLine = true,
                            label = { Text("Google API key") },
                            placeholder = { Text("Paste your InnerTube API key") },
                            visualTransformation = PasswordVisualTransformation()
                        )
                        Text(
                            "Enter your Google API key once. YtFlow stores it locally on this device; it is not written into the public GitHub repository.",
                            color = TextMuted,
                            fontSize = 11.sp
                        )
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Button(
                                enabled = !apiKeyTesting && innerTubeApiKey.isNotBlank(),
                                onClick = {
                                    preferences.innerTubeApiKey = innerTubeApiKey.trim()
                                    apiKeyTesting = true
                                    apiKeyTestMessage = "Testing InnerTube connection…"
                                    lifecycleScope.launch {
                                        apiKeyTestMessage = runCatching { api.testConnection() }
                                            .getOrElse { "Connection failed: ${it.message ?: "Unknown error"}" }
                                        apiKeyTesting = false
                                    }
                                },
                                colors = ButtonDefaults.buttonColors(containerColor = AccentRed)
                            ) {
                                Text(if (apiKeyTesting) "Testing…" else "Save & test key")
                            }
                            TextButton(
                                onClick = {
                                    innerTubeApiKey = ""
                                    preferences.innerTubeApiKey = ""
                                    apiKeyTestMessage = "Saved API key cleared."
                                }
                            ) { Text("Clear", color = TextMuted) }
                        }
                        if (apiKeyTestMessage.isNotBlank()) {
                            Text(apiKeyTestMessage, color = if (apiKeyTestMessage.startsWith("Connected")) Color(0xFF70D69B) else TextMuted, fontSize = 11.sp)
                        }
'''
    s = s.replace(old_status, new_status, 1)
main_file.write_text(s)

print("Applied runtime InnerTube API-key settings patch successfully.")
