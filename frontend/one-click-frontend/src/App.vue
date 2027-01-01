<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import AppIcon from './components/AppIcon.vue'
import DestinationArt from './components/DestinationArt.vue'

const input = ref('')
const textarea = ref(null)
const followup = ref('')
const conversation = ref([])
const isFollowingUp = ref(false)
const resultSection = ref(null)
const busy = ref(false)
const error = ref('')
const result = ref(null)
const mode = ref('plan')
const activeId = ref(null)
const health = ref(null)
const healthFailed = ref(false)
const copied = ref(false)
const storageKey = 'roam-travel-plans-v1'
const history = ref([])
const destinations = [
  {
    city: '杭州',
    subtitle: '把日子，过成一首诗',
    tag: '湖畔慢游',
    kind: 'lake',
    prompt:
      '11月10日从上海去杭州，两个人玩3天，人均预算2000元，想逛西湖、喝茶，节奏轻松一点。请给出一份行程建议。',
  },
  {
    city: '大理',
    subtitle: '去有风的地方，发会儿呆',
    tag: '山野放空',
    kind: 'mountain',
    prompt:
      '我想下个月去大理玩5天，两个人，人均预算4000元，喜欢自然风景、咖啡和洱海骑行，不要太赶。请帮我规划行程。',
  },
  {
    city: '京都',
    subtitle: '转角，遇见另一种日常',
    tag: '城市漫步',
    kind: 'city',
    prompt:
      '我想明年春天去京都玩4天，从上海出发，两个人，人均预算8000元，喜欢寺庙、樱花和当地美食。请帮我整理旅行需求和行程建议。',
  },
]
const intent = computed(() => result.value?.travel_intent)
const supplements = computed(() =>
  conversation.value.slice(2).filter((message) => message.role === 'user'),
)
const toolLabels = {
  get_TravelIntentReport: '理解出行需求',
  web_search: '搜索旅行信息',
  search_weather_and_parse: '查询目的地天气',
  recommend_attractions: '查找景点',
  get_ticket_info: '查询门票',
  book_attraction_ticket: '匹配票务方案',
}
const usedTools = computed(() => [
  ...new Set(
    (result.value?.messages || [])
      .filter((message) => message.type === 'tool')
      .map((message) => toolLabels[message.name] || message.name)
      .filter(Boolean),
  ),
])
const destinationNames = computed(
  () =>
    intent.value?.destinations
      ?.map((item) => item.location)
      .filter(Boolean)
      .join(' → ') || '目的地待定',
)
const summary = computed(() => [
  { icon: 'calendar', label: '出发日期', value: intent.value?.departure_date || '还未确定' },
  { icon: 'calendar', label: '返程日期', value: intent.value?.return_date || '还未确定' },
  {
    icon: 'sun',
    label: '旅行天数',
    value: intent.value?.duration_days ? `${intent.value.duration_days} 天` : '还未确定',
  },
  {
    icon: 'people',
    label: '同行人数',
    value: intent.value?.person_count ? `${intent.value.person_count} 人` : '还未确定',
  },
  {
    icon: 'wallet',
    label: '人均预算',
    value:
      intent.value?.budget_per_person != null
        ? `¥ ${Number(intent.value.budget_per_person).toLocaleString('zh-CN')}`
        : '还未确定',
  },
])
// Render a small Markdown subset as text nodes, never raw model HTML.
const replyBlocks = computed(() => {
  const lines = String(result.value?.reply || '')
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
  const blocks = []
  for (let index = 0; index < lines.length; index++) {
    const text = lines[index]
    if (text.startsWith('|') && /^\|?[\s:|\-]+\|?$/.test(lines[index + 1] || '')) {
      const cells = (row) =>
        row
          .replace(/^\||\|$/g, '')
          .split('|')
          .map((cell) => cell.trim().replaceAll('**', ''))
      const table = { type: 'table', headings: cells(text), rows: [] }
      index += 2
      while (index < lines.length && lines[index].startsWith('|')) {
        table.rows.push(cells(lines[index]))
        index++
      }
      index--
      blocks.push(table)
      continue
    }
    const clean = text.replace(/^#{1,4}\s+|^[-*]\s+/, '')
    blocks.push({
      type: /^#{1,4}\s/.test(text)
        ? 'heading'
        : /^[-*]\s/.test(text)
          ? 'bullet'
          : /^---+$/.test(text)
            ? 'divider'
            : 'text',
      text: clean,
      parts: clean.split(/(\*\*.*?\*\*)/g).map((part) => ({
        bold: part.startsWith('**') && part.endsWith('**'),
        text: part.startsWith('**') && part.endsWith('**') ? part.slice(2, -2) : part,
      })),
    })
  }
  return blocks
})

onMounted(async () => {
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey) || '[]')
    history.value = Array.isArray(stored)
      ? stored
          .filter(
            (item) =>
              item && typeof item.query === 'string' && item.result && typeof item.id === 'number',
          )
          .slice(0, 8)
      : []
  } catch {
    history.value = []
  }
  try {
    const response = await fetch('/health')
    if (!response.ok) throw new Error('offline')
    health.value = await response.json()
  } catch {
    healthFailed.value = true
  }
})
function saveHistory() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(history.value))
  } catch {
    /* Browser storage is optional. */
  }
}
function newPlan() {
  if (busy.value) return
  input.value = ''
  result.value = null
  error.value = ''
  activeId.value = null
  followup.value = ''
  conversation.value = []
  isFollowingUp.value = false
  nextTick(() => textarea.value?.focus())
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function useInspiration(item) {
  input.value = item.prompt
  nextTick(() => textarea.value?.focus())
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
function openPlan(item) {
  if (busy.value || !item) return
  input.value = item.query
  result.value = item.result
  activeId.value = item.id
  error.value = ''
  mode.value = item.mode || 'plan'
  followup.value = ''
  isFollowingUp.value = false
  // Existing saved journeys predate multi-turn support; restore their first exchange.
  conversation.value = item.turns?.length
    ? item.turns
    : [
        { role: 'user', content: item.query },
        { role: 'assistant', content: item.result.reply || '已整理出行需求。' },
      ]
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
async function submit(continueTrip = false) {
  const query = (continueTrip ? followup.value : input.value).trim()
  if (!query || busy.value || (continueTrip && !result.value)) return
  isFollowingUp.value = continueTrip
  if (continueTrip && conversation.value.length >= 40) {
    error.value = '这趟旅程的对话已较长，请把最新需求整理到新旅程中继续。'
    return
  }
  const previousResult = result.value
  const previousTurns = continueTrip ? [...conversation.value] : []
  const planMode = continueTrip || mode.value === 'plan'
  busy.value = true
  error.value = ''
  if (!continueTrip) result.value = null
  copied.value = false
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 180000)
  try {
    const response = await fetch(planMode ? '/api/v1/chat' : '/api/v1/parse-intent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_input: query,
        ...(continueTrip
          ? {
              history: previousTurns,
              travel_intent: previousResult.travel_intent,
              weather: previousResult.weather,
            }
          : {}),
      }),
      signal: controller.signal,
    })
    const data = await response.json()
    if (!response.ok)
      throw new Error(
        typeof data.detail === 'string' ? data.detail : '暂时没能完成规划，请稍后再试。',
      )
    result.value = planMode ? data : { travel_intent: data, reply: '', messages: [] }
    conversation.value = [
      ...previousTurns,
      { role: 'user', content: query },
      { role: 'assistant', content: result.value.reply || '已整理出行需求。' },
    ]
    if (continueTrip) {
      followup.value = ''
      mode.value = 'plan'
    }
    const item = {
      id: continueTrip && activeId.value ? activeId.value : Date.now(),
      title:
        data.travel_intent?.destinations?.[0]?.location ||
        data.destinations?.[0]?.location ||
        query.slice(0, 12),
      query: continueTrip ? input.value : query,
      result: result.value,
      mode: mode.value,
      turns: conversation.value,
    }
    history.value = [item, ...history.value.filter((saved) => saved.id !== item.id)].slice(0, 8)
    activeId.value = item.id
    saveHistory()
    if (continueTrip) {
      await nextTick()
      resultSection.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  } catch (failure) {
    error.value =
      failure.name === 'AbortError'
        ? '这次规划用时较长，请精简需求后重试。'
        : failure.message || '连接暂时中断，请稍后再试。'
  } finally {
    clearTimeout(timeout)
    busy.value = false
  }
}
function handleKeydown(event, continueTrip = false) {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !event.isComposing) {
    event.preventDefault()
    submit(continueTrip)
  }
}
async function copyResult() {
  try {
    await navigator.clipboard.writeText(
      result.value?.reply || JSON.stringify(intent.value, null, 2),
    )
    copied.value = true
    setTimeout(() => {
      copied.value = false
    }, 2000)
  } catch {
    error.value = '暂时无法复制，请直接选择结果文字。'
  }
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <a class="brand" href="/" aria-label="漫游首页"
        ><span class="brand-symbol"><AppIcon name="compass" /></span
        ><span>漫游<span class="brand-en">ROAM</span></span></a
      >
      <p class="brand-description">把想出发，变成出发。</p>
      <button class="new-plan" :disabled="busy" @click="newPlan">
        <AppIcon name="plus" />开启新旅程<AppIcon name="arrow" />
      </button>
      <div class="sidebar-section-label">你的旅行空间</div>
      <button class="sidebar-link selected" :disabled="busy" @click="newPlan">
        <AppIcon name="compass" />旅行规划<span class="tiny-dot"></span>
      </button>
      <a class="sidebar-link" href="#inspiration"><AppIcon name="sparkles" />寻找灵感</a>
      <div class="history-section">
        <div class="sidebar-section-label">
          最近的旅程<span>{{ history.length ? String(history.length).padStart(2, '0') : '' }}</span>
        </div>
        <div v-if="!history.length" class="history-empty">
          <AppIcon name="route" />
          <p>下一段故事，从这里开始</p>
          <span>生成的旅程会保存在这台设备</span>
        </div>
        <button
          v-for="item in history"
          :key="item.id"
          class="history-item"
          :class="{ active: activeId === item.id }"
          :disabled="busy"
          @click="openPlan(item)"
        >
          <AppIcon name="pin" /><span>{{ item.title }}</span
          ><small>{{
            new Date(item.id).toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
          }}</small>
        </button>
      </div>
      <div class="sidebar-bottom">
        <div class="sidebar-note">
          <span class="note-spark">✳</span>
          <p>世界很大，<br />不妨慢慢走。</p>
          <span class="note-line"></span>
        </div>
        <div class="local-profile">
          <span class="avatar"><AppIcon name="sun" /></span
          ><span>自由旅行者<small>我的私人旅行空间</small></span
          ><AppIcon name="leaf" />
        </div>
      </div>
    </aside>
    <main class="main-content">
      <header class="topbar">
        <span class="breadcrumb">我的空间<span>/</span><strong>旅行规划</strong></span
        ><span
          class="connection-badge"
          :class="{ offline: healthFailed || health?.llm_configured === false }"
          ><i></i
          >{{
            healthFailed
              ? '服务暂未连接'
              : health?.llm_configured
                ? '旅行助手已就绪'
                : health
                  ? '等待模型配置'
                  : '正在连接'
          }}</span
        >
      </header>
      <div v-if="history.length" class="mobile-history">
        <label for="recent-plan">最近的旅程</label>
        <select
          id="recent-plan"
          :value="activeId || ''"
          :disabled="busy"
          @change="openPlan(history.find((item) => item.id === Number($event.target.value)))"
        >
          <option value="" disabled>查看已保存的旅程</option>
          <option v-for="item in history" :key="item.id" :value="item.id">
            {{ item.title }} · {{ new Date(item.id).toLocaleDateString('zh-CN') }}
          </option>
        </select>
      </div>
      <div class="workspace">
        <section class="hero">
          <div>
            <div class="eyebrow"><span></span> A LITTLE PLAN. A GREAT JOURNEY.</div>
            <h1>下一站，<span>想去哪里？</span></h1>
            <p>一个念头就够了。剩下的旅程，我们一起慢慢规划。</p>
          </div>
          <div class="hero-art" aria-hidden="true">
            <svg viewBox="0 0 200 150" fill="none">
              <circle cx="105" cy="78" r="52" fill="#e8ede2" />
              <circle cx="105" cy="78" r="38" stroke="#c2cfb6" stroke-dasharray="3 6" />
              <path
                d="M22 121c21-35 44 17 70-15 20-25-30-37-13-60 13-17 37-2 63-13"
                stroke="#9aa88d"
                stroke-width="1.6"
                stroke-dasharray="4 6"
              />
              <path d="m126 39 43-24-14 46-11-16-18-6Z" fill="#58714a" />
              <path d="m144 45 25-30-32 26" stroke="#f8f8f0" stroke-width="1.3" />
              <path d="m144 45-2 12 8-4" fill="#819575" />
              <circle cx="46" cy="33" r="9" fill="#eac19f" />
              <path d="M166 101v14m-7-7h14M31 75v8m-4-4h8" stroke="#c6b087" stroke-width="1.5" />
              <path d="m102 128 5-8 5 8" stroke="#c6b087" stroke-width="1.4" /></svg
            ><span>let's wander a little</span>
          </div>
        </section>
        <form class="composer" @submit.prevent="submit()">
          <label class="composer-label" for="travel-input"
            ><AppIcon name="sparkles" />说说你的旅行想法</label
          >
          <textarea
            id="travel-input"
            ref="textarea"
            v-model="input"
            :disabled="busy"
            maxlength="10000"
            placeholder="比如，下个月想和朋友去大理待五天，预算每人 4000 元。想看看洱海，喝喝咖啡，不要太赶……"
            @keydown="handleKeydown"
          ></textarea>
          <div class="composer-bottom">
            <div class="mode-switch" aria-label="规划方式">
              <button
                type="button"
                :class="{ active: mode === 'plan' }"
                :aria-pressed="mode === 'plan'"
                :disabled="busy"
                @click="mode = 'plan'"
              >
                <AppIcon name="sparkles" />智能规划</button
              ><button
                type="button"
                :class="{ active: mode === 'intent' }"
                :aria-pressed="mode === 'intent'"
                :disabled="busy"
                @click="mode = 'intent'"
              >
                整理需求
              </button>
            </div>
            <div class="submit-wrap">
              <span>⌘ / Ctrl + Enter</span
              ><button class="submit-button" type="submit" :disabled="!input.trim() || busy">
                <span v-if="busy" class="spinner"></span
                ><template v-else
                  ><span>{{ mode === 'plan' ? '开始规划' : '整理需求' }}</span
                  ><AppIcon name="arrow" /></template
                ><span v-if="busy">正在规划</span>
              </button>
            </div>
          </div>
        </form>
        <div class="below-composer">
          <span><AppIcon name="lock" />旅行记录仅保存在本机浏览器</span
          ><span v-if="health && !health.search_configured" class="service-note"
            >实时天气与联网搜索暂未开启</span
          >
        </div>
        <div v-if="error && !isFollowingUp" class="error-message" role="alert">
          <AppIcon name="info" /><span>{{ error }}</span
          ><button type="button" @click="error = ''" aria-label="关闭提示">×</button>
        </div>
        <section v-if="busy && !isFollowingUp" class="loading-panel" aria-live="polite">
          <span class="loading-compass"><AppIcon name="compass" /></span>
          <div>
            <h2>好旅程，值得一点点等待</h2>
            <p>正在理解你的想法，梳理目的地、时间和偏好…</p>
          </div>
          <span class="loading-dots">•••</span>
        </section>
        <section v-if="result" ref="resultSection" class="result-section" aria-live="polite">
          <div class="section-heading">
            <div>
              <span class="eyebrow">YOUR NEXT CHAPTER</span>
              <h2>{{ supplements.length ? '你的旅程，已更新' : '你的旅程，渐渐清晰' }}</h2>
            </div>
            <button class="text-button" @click="copyResult">
              <AppIcon :name="copied ? 'check' : 'copy'" />{{ copied ? '已复制' : '复制结果' }}
            </button>
          </div>
          <div v-if="intent" class="trip-summary">
            <div class="trip-route">
              <span class="route-icon"><AppIcon name="pin" /></span>
              <div>
                <small>{{ intent.origin || '出发地待定' }}<span>出发</span></small>
                <h3>{{ destinationNames }}</h3>
              </div>
              <span class="trip-tag">{{ intent.transport_mode || '随心出发' }}</span>
            </div>
            <div class="summary-grid">
              <div v-for="item in summary" :key="item.label">
                <AppIcon :name="item.icon" /><span
                  >{{ item.label }}<strong>{{ item.value }}</strong></span
                >
              </div>
            </div>
            <div v-if="intent.extra_needs_and_preferences?.length" class="preferences">
              <span v-for="preference in intent.extra_needs_and_preferences" :key="preference">{{
                preference
              }}</span>
            </div>
          </div>
          <article v-if="result.reply" class="reply-card">
            <div class="reply-label"><AppIcon name="compass" /><span>漫游为你整理</span></div>
            <div class="reply-content">
              <template v-for="(block, index) in replyBlocks" :key="index"
                ><hr v-if="block.type === 'divider'" />
                <h3 v-else-if="block.type === 'heading'">{{ block.text.replaceAll('**', '') }}</h3>
                <div v-else-if="block.type === 'table'" class="reply-table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th
                          v-for="(heading, cellIndex) in block.headings"
                          :key="cellIndex"
                          scope="col"
                        >
                          {{ heading }}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr v-for="(row, rowIndex) in block.rows" :key="rowIndex">
                        <td v-for="(cell, cellIndex) in row" :key="cellIndex">{{ cell }}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
                <p v-else :class="{ 'reply-bullet': block.type === 'bullet' }">
                  <template v-for="(part, partIndex) in block.parts" :key="partIndex"
                    ><strong v-if="part.bold">{{ part.text }}</strong
                    ><template v-else>{{ part.text }}</template></template
                  >
                </p></template
              >
            </div>
            <div v-if="usedTools.length" class="tool-trace">
              <span><AppIcon name="check" />处理步骤</span
              ><span v-for="tool in usedTools" :key="tool">{{ tool }}</span>
            </div>
          </article>
          <div v-if="result.weather?.repos?.length" class="weather-card">
            <h3><AppIcon name="sun" />目的地天气</h3>
            <div class="weather-days">
              <div v-for="day in result.weather.repos" :key="`${day.location}-${day.the_date}`">
                <span>{{ day.location }} · {{ day.the_date }}</span
                ><strong
                  >{{ day.condition }} {{ day.min_temp }}–{{ day.max_temp }}°{{
                    day.units === 'fahrenheit' ? 'F' : 'C'
                  }}</strong
                >
              </div>
            </div>
            <p>{{ result.weather.message }}</p>
          </div>
          <p class="result-note">行程供灵感参考，请在出行前核实开放时间、价格和预约要求。</p>
          <div v-if="supplements.length" class="supplement-history">
            <h3><AppIcon name="check" />已补充的信息</h3>
            <p v-for="(message, index) in supplements" :key="index">
              <span>{{ String(index + 1).padStart(2, '0') }}</span
              >{{ message.content }}
            </p>
          </div>
          <form class="followup-form" @submit.prevent="submit(true)">
            <label for="followup-input"><AppIcon name="sparkles" />继续补充，完善这趟旅程</label>
            <p>直接告诉我出发城市、日期、预算或偏好，不必重写原来的需求。</p>
            <textarea
              id="followup-input"
              v-model="followup"
              :disabled="busy"
              maxlength="10000"
              placeholder="比如：从北京出发，12月6日回来，想多留一天骑行。"
              @keydown="handleKeydown($event, true)"
            ></textarea>
            <div class="followup-actions">
              <span>{{
                busy && isFollowingUp
                  ? '正在结合前面的信息更新行程…'
                  : '会记住这趟旅程前面说过的内容'
              }}</span
              ><button class="submit-button" type="submit" :disabled="busy || !followup.trim()">
                <span v-if="busy && isFollowingUp" class="spinner"></span
                >{{ busy && isFollowingUp ? '正在更新' : '发送补充'
                }}<AppIcon v-if="!busy" name="arrow" />
              </button>
            </div>
            <div v-if="error && isFollowingUp" class="error-message" role="alert">
              <AppIcon name="info" /><span>{{ error }}</span>
            </div>
          </form>
        </section>
        <section id="inspiration" class="inspiration-section">
          <div class="section-heading">
            <div>
              <h2>还没想好？从一点灵感开始<span class="heading-dot">.</span></h2>
              <p>山川湖海，或城市街角，总有一个地方让你想出发。</p>
            </div>
            <span class="editorial-label">PICK YOUR MOOD <AppIcon name="arrow" /></span>
          </div>
          <div class="destination-grid">
            <button
              v-for="item in destinations"
              :key="item.city"
              type="button"
              class="destination-card"
              :disabled="busy"
              @click="useInspiration(item)"
              :aria-label="`用${item.city}旅行灵感填入需求`"
            >
              <div class="destination-picture">
                <DestinationArt :kind="item.kind" /><span class="destination-tag">{{
                  item.tag
                }}</span>
              </div>
              <div class="destination-caption">
                <div>
                  <h3>{{ item.city }}</h3>
                  <p>{{ item.subtitle }}</p>
                </div>
                <span class="destination-arrow"><AppIcon name="arrow" /></span>
              </div>
            </button>
          </div>
        </section>
        <footer class="page-footer">
          <span>少一点攻略焦虑，多一点出发的勇气。</span
          ><span>MADE FOR THE WANDERER IN YOU <AppIcon name="leaf" /></span>
        </footer>
      </div>
    </main>
  </div>
</template>
