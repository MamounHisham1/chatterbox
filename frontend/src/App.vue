<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const text = ref('')
const emotion = ref('neutral')
const selectedVoice = ref(null)
const voiceFiles = ref([])
const generating = ref(false)
const loading = ref(false)
const audioUrl = ref(null)
const audioFilename = ref(null)
const error = ref(null)
const uploadStatus = ref(null)
const history = ref([])
const historyOpen = ref(false)
const dragging = ref(false)

const emotions = [
  { value: 'neutral', label: 'Neutral', icon: '😐' },
  { value: 'happy', label: 'Happy', icon: '😊' },
  { value: 'sad', label: 'Sad', icon: '😢' },
  { value: 'dramatic', label: 'Dramatic', icon: '🎭' },
]

const charCount = computed(() => text.value.length)
const charWarning = computed(() => charCount.value > 2000)
const canGenerate = computed(() => text.value.trim().length > 0 && !generating.value)

const generationStartTime = ref(null)
const elapsedSeconds = ref(0)
const elapsedInterval = ref(null)
const apiStatus = ref('checking')

const formattedElapsedTime = computed(() => {
  const mins = Math.floor(elapsedSeconds.value / 60)
  const secs = elapsedSeconds.value % 60
  return `${mins}:${secs.toString().padStart(2, '0')}`
})

function startGenerationTimer() {
  generationStartTime.value = Date.now()
  elapsedSeconds.value = 0
  elapsedInterval.value = setInterval(() => {
    elapsedSeconds.value = Math.floor((Date.now() - generationStartTime.value) / 1000)
  }, 1000)
}

function stopGenerationTimer() {
  if (elapsedInterval.value) {
    clearInterval(elapsedInterval.value)
    elapsedInterval.value = null
  }
  generationStartTime.value = null
}

onMounted(() => {
  fetchVoices()
  fetchHistory()
  checkApiHealth()
  setInterval(checkApiHealth, 30000)
})

async function checkApiHealth() {
  try {
    const { data } = await axios.get('/health', { timeout: 5000 })
    apiStatus.value = data.model_loaded ? 'ready' : 'loading'
  } catch {
    apiStatus.value = 'offline'
  }
}

async function fetchVoices() {
  try {
    const { data } = await axios.get('/voices')
    voiceFiles.value = data.voices
  } catch { /* empty voices is fine */ }
}

async function fetchHistory() {
  try {
    const { data } = await axios.get('/history')
    history.value = data.files
  } catch { /* empty history is fine */ }
}

async function handleVoiceUpload(file) {
  if (!file) return
  uploadStatus.value = 'Uploading...'
  error.value = null
  const formData = new FormData()
  formData.append('file', file)
  try {
    const { data } = await axios.post('/upload-voice', formData)
    uploadStatus.value = `Uploaded: ${data.voice_id}`
    await fetchVoices()
    selectedVoice.value = data.voice_id
  } catch (e) {
    error.value = e.response?.data?.detail || 'Upload failed'
    uploadStatus.value = null
  }
}

function onFileSelect(e) {
  handleVoiceUpload(e.target.files[0])
}

function onDrop(e) {
  dragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) handleVoiceUpload(file)
}

function clearVoice() {
  selectedVoice.value = null
  uploadStatus.value = null
}

async function generate() {
  if (!canGenerate.value) return
  generating.value = true
  error.value = null
  audioUrl.value = null
  audioFilename.value = null
  startGenerationTimer()

  const formData = new FormData()
  formData.append('text', text.value)
  formData.append('emotion', emotion.value)
  if (selectedVoice.value) {
    formData.append('voice_id', selectedVoice.value)
  }

  try {
    const { data } = await axios.post('/generate', formData, {
      timeout: 300000,
    })
    audioFilename.value = data.filename
    audioUrl.value = `/audio/${data.filename}?t=${Date.now()}`
    await fetchHistory()
  } catch (e) {
    error.value = e.response?.data?.detail || 'Generation failed'
  } finally {
    generating.value = false
    stopGenerationTimer()
  }
}

function downloadAudio() {
  if (!audioFilename.value) return
  const a = document.createElement('a')
  a.href = `/audio/${audioFilename.value}`
  a.download = audioFilename.value
  a.click()
}

function playFromHistory(file) {
  audioFilename.value = file.filename
  audioUrl.value = `/audio/${file.filename}?t=${Date.now()}`
}

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1048576).toFixed(1)} MB`
}

function timeAgo(ts) {
  const diff = Date.now() / 1000 - ts
  if (diff < 60) return 'just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}
</script>

<template>
  <div class="min-h-screen bg-gray-950 text-gray-100">
    <!-- Header -->
    <header class="border-b border-gray-800 bg-gray-950/80 backdrop-blur-md sticky top-0 z-10">
      <div class="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center text-xl">
            🎙
          </div>
          <div>
            <h1 class="text-lg font-bold tracking-tight">Chatterbox TTS</h1>
            <p class="text-xs text-gray-500">AI Voice Generation Platform</p>
          </div>
        </div>
        <div class="flex items-center gap-4">
          <div class="flex items-center gap-2 text-xs" :class="{
            'text-emerald-400': apiStatus === 'ready',
            'text-amber-400': apiStatus === 'loading',
            'text-red-400': apiStatus === 'offline'
          }">
            <span v-if="apiStatus === 'ready'" class="relative flex h-2 w-2">
              <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            <span v-else-if="apiStatus === 'loading'" class="relative flex h-2 w-2">
              <span class="animate-pulse inline-flex h-2 w-2 rounded-full bg-amber-400"></span>
            </span>
            <span v-else class="relative flex h-2 w-2">
              <span class="inline-flex rounded-full h-2 w-2 bg-red-500"></span>
            </span>
            <span>{{ apiStatus === 'ready' ? 'Ready' : apiStatus === 'loading' ? 'Loading model...' : 'Offline' }}</span>
          </div>
        </div>
        <button
          @click="historyOpen = !historyOpen"
          class="text-sm text-gray-400 hover:text-white transition-colors flex items-center gap-1.5 px-3 py-1.5 rounded-lg hover:bg-gray-800"
        >
          <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
            <path stroke-linecap="round" stroke-linejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          History
          <span v-if="history.length" class="bg-violet-600 text-white text-xs rounded-full px-1.5 py-0.5 leading-none">
            {{ history.length }}
          </span>
        </button>
      </div>
    </header>

    <main class="max-w-4xl mx-auto px-6 py-8 space-y-6">
      <!-- Error -->
      <div v-if="error" class="bg-red-950/50 border border-red-800 rounded-xl px-5 py-4 flex items-start gap-3">
        <span class="text-red-400 text-lg">⚠</span>
        <div>
          <p class="text-red-200 font-medium">Error</p>
          <p class="text-red-300 text-sm">{{ error }}</p>
        </div>
      </div>

      <!-- Main Card -->
      <div class="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
        <!-- Text Input -->
        <div class="p-6 pb-4">
          <label class="block text-sm font-medium text-gray-400 mb-2">Enter your text</label>
          <textarea
            v-model="text"
            :disabled="generating"
            placeholder="Type or paste the text you want to convert to speech..."
            rows="6"
            class="w-full bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-violet-500 focus:border-transparent resize-none disabled:opacity-50 transition-all"
          ></textarea>
          <div class="flex justify-between mt-1.5 text-xs">
            <span :class="charWarning ? 'text-amber-400' : 'text-gray-600'">{{ charCount }} characters</span>
            <span v-if="charWarning" class="text-amber-400">Long text will be split into chunks</span>
          </div>
        </div>

        <!-- Controls Row -->
        <div class="px-6 pb-4 flex flex-wrap gap-4">
          <!-- Emotion Selector -->
          <div class="flex-1 min-w-[200px]">
            <label class="block text-sm font-medium text-gray-400 mb-2">Emotion</label>
            <div class="flex gap-2">
              <button
                v-for="e in emotions"
                :key="e.value"
                @click="emotion = e.value"
                :class="[
                  'flex-1 py-2.5 px-3 rounded-lg text-sm font-medium transition-all border',
                  emotion === e.value
                    ? 'bg-violet-600/20 border-violet-500 text-violet-300 ring-1 ring-violet-500/50'
                    : 'bg-gray-800 border-gray-700 text-gray-400 hover:border-gray-600 hover:text-gray-300'
                ]"
              >
                <span class="block text-lg mb-0.5">{{ e.icon }}</span>
                <span class="block text-xs">{{ e.label }}</span>
              </button>
            </div>
          </div>

          <!-- Voice Upload -->
          <div class="flex-1 min-w-[200px]">
            <label class="block text-sm font-medium text-gray-400 mb-2">Voice Clone (optional)</label>

            <!-- Drop zone -->
            <div
              @dragover.prevent="dragging = true"
              @dragleave="dragging = false"
              @drop.prevent="onDrop"
              :class="[
                'border-2 border-dashed rounded-xl p-4 text-center transition-all cursor-pointer',
                dragging ? 'border-violet-500 bg-violet-500/10' : 'border-gray-700 hover:border-gray-600',
                selectedVoice ? 'border-emerald-600 bg-emerald-950/20' : ''
              ]"
              @click="$refs.fileInput.click()"
            >
              <template v-if="selectedVoice">
                <div class="flex items-center justify-center gap-2 text-emerald-400">
                  <svg xmlns="http://www.w3.org/2000/svg" class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                  <span class="text-sm font-medium truncate">{{ selectedVoice }}</span>
                </div>
                <button @click.stop="clearVoice" class="mt-2 text-xs text-gray-500 hover:text-red-400">Remove</button>
              </template>
              <template v-else>
                <p class="text-sm text-gray-500">
                  <span class="text-violet-400 font-medium">Click to upload</span> or drag & drop
                </p>
                <p class="text-xs text-gray-600 mt-1">WAV, MP3, FLAC — 5–10 seconds recommended</p>
              </template>
            </div>
            <input ref="fileInput" type="file" accept="audio/*" class="hidden" @change="onFileSelect" />

            <!-- Existing voices -->
            <div v-if="voiceFiles.length > 0 && !selectedVoice" class="mt-2 space-y-1">
              <p class="text-xs text-gray-500">Or select an uploaded voice:</p>
              <button
                v-for="v in voiceFiles"
                :key="v.voice_id"
                @click="selectedVoice = v.voice_id"
                class="w-full text-left text-xs bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 hover:border-gray-600 transition-colors truncate"
              >
                {{ v.voice_id }} <span class="text-gray-600">({{ formatSize(v.size) }})</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Generate Button -->
        <div class="px-6 pb-6">
          <button
            @click="generate"
            :disabled="!canGenerate"
            :class="[
              'w-full py-3.5 rounded-xl font-semibold text-base transition-all',
              canGenerate
                ? 'bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 text-white shadow-lg shadow-violet-500/25 active:scale-[0.98]'
                : 'bg-gray-800 text-gray-500 cursor-not-allowed'
            ]"
          >
            <span v-if="generating" class="flex items-center justify-center gap-2">
              <svg class="animate-spin h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
              </svg>
              Generating... {{ formattedElapsedTime }}
            </span>
            <span v-else>Generate Speech</span>
          </button>
        </div>

        <!-- Audio Player -->
        <div v-if="audioUrl" class="border-t border-gray-800 bg-gray-900/50 px-6 py-5">
          <div class="flex items-center gap-4">
            <div class="flex-1">
              <p class="text-sm font-medium text-gray-300 mb-2">Generated Audio</p>
              <audio :src="audioUrl" controls class="w-full rounded-lg" style="height: 42px;"></audio>
            </div>
            <button
              @click="downloadAudio"
              class="shrink-0 bg-gray-800 hover:bg-gray-700 border border-gray-700 rounded-xl px-4 py-2.5 flex items-center gap-2 text-sm font-medium transition-colors"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Download .wav
            </button>
          </div>
        </div>
      </div>

      <!-- History Panel -->
      <div v-if="historyOpen" class="bg-gray-900 border border-gray-800 rounded-2xl overflow-hidden">
        <div class="px-6 py-4 border-b border-gray-800 flex items-center justify-between">
          <h2 class="font-semibold">Generation History</h2>
          <button @click="historyOpen = false" class="text-gray-500 hover:text-white">✕</button>
        </div>
        <div class="divide-y divide-gray-800 max-h-80 overflow-y-auto">
          <button
            v-for="f in history"
            :key="f.filename"
            @click="playFromHistory(f)"
            class="w-full flex items-center gap-3 px-6 py-3 hover:bg-gray-800/50 transition-colors text-left"
          >
            <div class="w-8 h-8 rounded-lg bg-violet-600/20 flex items-center justify-center text-violet-400">
              ▶
            </div>
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium truncate">{{ f.filename }}</p>
              <p class="text-xs text-gray-500">{{ formatSize(f.size) }} · {{ timeAgo(f.created) }}</p>
            </div>
            <a
              :href="f.url"
              :download="f.filename"
              @click.stop
              class="text-gray-500 hover:text-white p-1"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                <path stroke-linecap="round" stroke-linejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
            </a>
          </button>
          <div v-if="!history.length" class="px-6 py-8 text-center text-gray-600 text-sm">
            No generated audio yet
          </div>
        </div>
      </div>

      <!-- CPU Warning -->
      <p class="text-center text-xs text-gray-600">
        Running on CPU — generation may take 30s+ per chunk. GPU support available when CUDA is detected.
      </p>
    </main>
  </div>
</template>
