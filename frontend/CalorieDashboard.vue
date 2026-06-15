<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowRight, DataLine, ForkSpoon, Lightning, Plus, Refresh, Timer } from '@element-plus/icons-vue'

const API_BASE = 'http://127.0.0.1:5000/api'

const currentUser = ref(null)
const foods = ref([])
const exercises = ref([])
const diaryRows = ref([])
const exerciseRows = ref([])
const summaries = ref([])
const aiPlans = ref([])
const loading = ref(false)
const aiLoading = ref(false)
const activeDiaryTab = ref('today')
const lastSyncedAt = ref('--:--')
const authMode = ref('login')
const loginForm = reactive({ username: '', password: '' })
const editingFoodId = ref(null)
const editingExerciseId = ref(null)

const form = reactive({
  foodId: null,
  weight: null,
})

const customFoodForm = reactive({
  FoodName: '',
  FoodCategory: '个人食物',
  CaloriesPer100g: null,
  ProteinPer100g: null,
  CarbsPer100g: null,
  FatPer100g: null,
})

const customExerciseForm = reactive({
  ExerciseName: '',
  CaloriesPerMinute: null,
})

const exerciseForm = reactive({
  exerciseId: null,
  duration: null,
})

const aiForm = reactive({
  question: '',
})

const profileForm = reactive({
  Gender: '男',
  Age: 25,
  HeightCm: 170,
  WeightKg: 65,
  ActivityFactor: 1.4,
  TargetIntakeCalories: 1800,
  TargetExerciseCalories: 300,
})

const activityInput = reactive({
  dailyActivity: 'sedentary',
  weeklyExerciseTimes: 3,
  exerciseMinutes: 45,
})

const dailyActivityOptions = [
  { label: '久坐办公', value: 'sedentary', base: 1.2 },
  { label: '经常走动', value: 'standing', base: 1.3 },
  { label: '轻体力工作', value: 'light_labor', base: 1.4 },
  { label: '重体力工作', value: 'heavy_labor', base: 1.55 },
]

const today = new Date().toISOString().slice(0, 10)

const foodGroups = computed(() => {
  const groups = new Map()
  foods.value.forEach((food) => {
    const category = food.FoodCategory || '其他'
    if (!groups.has(category)) {
      groups.set(category, [])
    }
    groups.get(category).push(food)
  })
  return Array.from(groups.entries()).map(([label, options]) => ({ label, options }))
})

const customFoods = computed(() => foods.value.filter((food) => Number(food.IsSystem) === 0))
const customExercises = computed(() => exercises.value.filter((exercise) => Number(exercise.IsSystem) === 0))

const todaySummary = computed(() => {
  return summaries.value.find((summary) => toDateKey(summary.LogDate) === today)
})

const bmr = computed(() => {
  const weight = toNumber(profileForm.WeightKg)
  const height = toNumber(profileForm.HeightCm)
  const age = toNumber(profileForm.Age)
  const base = 10 * weight + 6.25 * height - 5 * age
  return Math.round(profileForm.Gender === '女' ? base - 161 : base + 5)
})

const calculatedActivityFactor = computed(() => {
  const base = dailyActivityOptions.find((item) => item.value === activityInput.dailyActivity)?.base ?? 1.2
  const weeklyMinutes = toNumber(activityInput.weeklyExerciseTimes) * toNumber(activityInput.exerciseMinutes)
  let exerciseBonus = 0
  if (weeklyMinutes >= 450) {
    exerciseBonus = 0.35
  } else if (weeklyMinutes >= 300) {
    exerciseBonus = 0.25
  } else if (weeklyMinutes >= 150) {
    exerciseBonus = 0.15
  } else if (weeklyMinutes >= 60) {
    exerciseBonus = 0.05
  }
  return Math.min(1.9, Number((base + exerciseBonus).toFixed(3)))
})

const tdee = computed(() => Math.round(bmr.value * calculatedActivityFactor.value))
const recommendedIntakeGoal = computed(() => Math.max(1200, Math.round(tdee.value)))
const recommendedExerciseGoal = computed(() => Math.max(150, Math.round(tdee.value * 0.15 / 10) * 10))
const dailyGoal = computed(() => toNumber(profileForm.TargetIntakeCalories) || recommendedIntakeGoal.value)
const exerciseGoal = computed(() => toNumber(profileForm.TargetExerciseCalories) || recommendedExerciseGoal.value)

const todayIntake = computed(() => {
  if (todaySummary.value) {
    return toNumber(todaySummary.value.TotalIntakeCalories)
  }
  return diaryRows.value
    .filter((row) => toDateKey(row.LogDate) === today)
    .reduce((sum, row) => sum + toNumber(row.TotalFoodCalories), 0)
})

const exerciseBurn = computed(() => {
  if (todaySummary.value) {
    return toNumber(todaySummary.value.TotalExerciseCalories)
  }
  return exerciseRows.value
    .filter((row) => toDateKey(row.LogDate) === today)
    .reduce((sum, row) => sum + toNumber(row.TotalExerciseCalories), 0)
})

const calorieDeficit = computed(() => Math.max(tdee.value + exerciseBurn.value - todayIntake.value, 0))
const intakeProgress = computed(() => Math.min(100, Math.round((todayIntake.value / dailyGoal.value) * 100)))
const burnProgress = computed(() => Math.min(100, Math.round((exerciseBurn.value / exerciseGoal.value) * 100)))
const latestAiPlan = computed(() => aiPlans.value[0] || null)
const latestAiTasks = computed(() => latestAiPlan.value?.Tasks || [])
const visibleAiTasks = computed(() => latestAiTasks.value.filter((task) => !task.IsAutoCompletedToday))
const aiTaskProgress = computed(() => {
  if (!latestAiTasks.value.length) {
    return 0
  }
  const completed = latestAiTasks.value.filter((task) => task.IsCompleted || task.IsAutoCompletedToday).length
  return Math.round((completed / latestAiTasks.value.length) * 100)
})
const macroTotals = computed(() => {
  return latestAiPlan.value?.TodayMacros || {
    TotalProteinGrams: todaySummary.value?.TotalProteinGrams || 0,
    TotalCarbsGrams: todaySummary.value?.TotalCarbsGrams || 0,
    TotalFatGrams: todaySummary.value?.TotalFatGrams || 0,
    MissingMacroFoodCount: todaySummary.value?.MissingMacroFoodCount || 0,
  }
})
const macroTargets = computed(() => {
  const targets = { protein: null, carbs: null, fat: null }
  latestAiTasks.value.forEach((task) => {
    if (task.TaskType === 'macro' && task.TargetMacro && task.TargetValue) {
      targets[task.TargetMacro] = toNumber(task.TargetValue)
    }
  })
  return targets
})
const macroProgressRows = computed(() => [
  {
    key: 'protein',
    label: '蛋白质',
    current: toNumber(macroTotals.value.TotalProteinGrams),
    target: macroTargets.value.protein,
    color: 'var(--accent-mint)',
  },
  {
    key: 'carbs',
    label: '碳水',
    current: toNumber(macroTotals.value.TotalCarbsGrams),
    target: macroTargets.value.carbs,
    color: 'var(--accent-gold)',
  },
  {
    key: 'fat',
    label: '脂肪',
    current: toNumber(macroTotals.value.TotalFatGrams),
    target: macroTargets.value.fat,
    color: 'var(--accent-coral)',
  },
])

const visibleDiaryRows = computed(() => {
  if (activeDiaryTab.value === 'today') {
    return diaryRows.value.filter((row) => toDateKey(row.LogDate) === today)
  }
  return diaryRows.value
})

const categoryBreakdown = computed(() => {
  const totals = new Map()
  diaryRows.value
    .filter((row) => toDateKey(row.LogDate) === today)
    .forEach((row) => {
      const category = row.FoodCategory || '其他'
      totals.set(category, (totals.get(category) || 0) + toNumber(row.TotalFoodCalories))
    })

  const totalCalories = Array.from(totals.values()).reduce((sum, value) => sum + value, 0)
  if (!totalCalories) {
    return [{ label: '暂无记录', value: 0, tone: 'var(--accent-sky)' }]
  }

  const tones = ['var(--accent-gold)', 'var(--accent-mint)', 'var(--accent-sky)', 'var(--accent-coral)', 'var(--accent-lime)']
  return Array.from(totals.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([label, calories], index) => ({
      label,
      value: Math.round((calories / totalCalories) * 100),
      tone: tones[index % tones.length],
    }))
})

const trendPoints = computed(() => {
  const values = summaries.value
    .slice()
    .sort((a, b) => new Date(a.LogDate) - new Date(b.LogDate))
    .slice(-7)
    .map((item) => toNumber(item.TotalIntakeCalories))

  if (!values.length) {
    return [12, 18, 16, 24, 21, 28, 32]
  }

  const max = Math.max(...values, 1)
  return values.map((value) => 14 + Math.round((value / max) * 76))
})

const trendPath = computed(() => {
  const width = 320
  const height = 110
  const points = trendPoints.value
  const step = width / Math.max(points.length - 1, 1)
  return points
    .map((point, index) => {
      const x = index * step
      const y = height - point
      return `${index === 0 ? 'M' : 'L'} ${x.toFixed(2)} ${y.toFixed(2)}`
    })
    .join(' ')
})

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    ...options,
  })
  const payload = await response.json()
  if (!response.ok || !payload.ok) {
    throw new Error(payload.error || '请求失败')
  }
  return payload.data ?? payload
}

async function loadBootstrap() {
  loading.value = true
  try {
    const [me, foodList, exerciseList] = await Promise.all([
      request('/me'),
      request('/foods'),
      request('/exercises'),
    ])
    currentUser.value = me
    Object.assign(profileForm, normalizeProfile(me))
    hydrateActivityInputs(profileForm.ActivityFactor)
    foods.value = foodList
    exercises.value = exerciseList
    await loadDashboard()
  } catch (error) {
    currentUser.value = null
    if (error.message !== '请先登录') {
      ElMessage.error(error.message)
    }
  } finally {
    loading.value = false
  }
}

async function login() {
  if (!loginForm.username.trim() || !loginForm.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  try {
    await request(authMode.value === 'login' ? '/login' : '/register', {
      method: 'POST',
      body: JSON.stringify({
        username: loginForm.username.trim(),
        password: loginForm.password,
      }),
    })
    await loadBootstrap()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function logout() {
  await request('/logout', { method: 'POST' })
  currentUser.value = null
  diaryRows.value = []
  summaries.value = []
  exerciseRows.value = []
  aiPlans.value = []
}

async function loadDashboard() {
  if (!currentUser.value?.UserID) {
    return
  }

  loading.value = true
  try {
    const [rows, summaryRows, exerciseLogRows, planRows] = await Promise.all([
      request('/user-daily-diet'),
      request('/daily-summary'),
      request('/exercise-logs'),
      request('/ai/plans'),
    ])
    diaryRows.value = rows
    summaries.value = summaryRows
    exerciseRows.value = exerciseLogRows
    aiPlans.value = planRows
    lastSyncedAt.value = new Date().toLocaleTimeString('zh-CN', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    })
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function pushRipple(event) {
  const button = event.currentTarget
  const ripple = document.createElement('span')
  ripple.className = 'ripple'
  const rect = button.getBoundingClientRect()
  const size = Math.max(rect.width, rect.height)
  ripple.style.width = `${size}px`
  ripple.style.height = `${size}px`
  ripple.style.left = `${event.clientX - rect.left - size / 2}px`
  ripple.style.top = `${event.clientY - rect.top - size / 2}px`
  button.appendChild(ripple)
  ripple.addEventListener('animationend', () => ripple.remove())
}

async function submitFood(event) {
  pushRipple(event)
  if (!form.foodId || !form.weight) {
    ElMessage.warning('请选择食物并填写重量')
    return
  }

  try {
    await request('/diet-logs', {
      method: 'POST',
      body: JSON.stringify({
        food_id: form.foodId,
        weight_grams: Number(form.weight),
        log_date: today,
      }),
    })
    ElMessage.success('饮食记录已添加')
    form.foodId = null
    form.weight = null
    await loadDashboard()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function deleteDietLog(row) {
  if (!window.confirm(`删除「${row.FoodName}」这条饮食记录吗？`)) {
    return
  }
  try {
    await request(`/diet-logs/${row.LogID}`, { method: 'DELETE' })
    ElMessage.success('饮食记录已删除')
    await loadDashboard()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function editDietLogWeight(row) {
  const input = window.prompt(`修改「${row.FoodName}」的重量（克）`, toNumber(row.WeightGrams).toFixed(0))
  if (input === null) {
    return
  }
  const newWeight = Number(input)
  if (!Number.isFinite(newWeight) || newWeight <= 0) {
    ElMessage.warning('请输入大于 0 的重量')
    return
  }
  try {
    await request(`/diet-logs/${row.LogID}`, {
      method: 'PUT',
      body: JSON.stringify({ new_weight_grams: newWeight }),
    })
    ElMessage.success('饮食重量已更新')
    await loadDashboard()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function submitExercise(event) {
  pushRipple(event)
  if (!exerciseForm.exerciseId || !exerciseForm.duration) {
    ElMessage.warning('请选择运动并填写时长')
    return
  }

  try {
    await request('/exercise-logs', {
      method: 'POST',
      body: JSON.stringify({
        exercise_id: exerciseForm.exerciseId,
        duration_minutes: Number(exerciseForm.duration),
        log_date: today,
      }),
    })
    ElMessage.success('运动记录已添加')
    exerciseForm.exerciseId = null
    exerciseForm.duration = null
    await loadDashboard()
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function saveCustomFood() {
  if (!customFoodForm.FoodName || !customFoodForm.CaloriesPer100g) {
    ElMessage.warning('请填写食物名称和热量')
    return
  }
  try {
    const path = editingFoodId.value ? `/foods/${editingFoodId.value}` : '/foods'
    await request(path, {
      method: editingFoodId.value ? 'PUT' : 'POST',
      body: JSON.stringify(customFoodForm),
    })
    ElMessage.success(editingFoodId.value ? '个人食物已更新' : '个人食物已添加')
    editingFoodId.value = null
    resetCustomFoodForm()
    foods.value = await request('/foods')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function editCustomFood(food) {
  editingFoodId.value = food.FoodID
  Object.assign(customFoodForm, {
    FoodName: food.FoodName,
    FoodCategory: food.FoodCategory,
    CaloriesPer100g: food.CaloriesPer100g,
    ProteinPer100g: food.ProteinPer100g,
    CarbsPer100g: food.CarbsPer100g,
    FatPer100g: food.FatPer100g,
  })
}

function resetCustomFoodForm() {
  Object.assign(customFoodForm, {
    FoodName: '',
    FoodCategory: '个人食物',
    CaloriesPer100g: null,
    ProteinPer100g: null,
    CarbsPer100g: null,
    FatPer100g: null,
  })
}

async function deleteCustomFood(food) {
  if (!window.confirm(`删除个人食物「${food.FoodName}」吗？`)) {
    return
  }
  try {
    await request(`/foods/${food.FoodID}`, { method: 'DELETE' })
    if (editingFoodId.value === food.FoodID) {
      editingFoodId.value = null
      resetCustomFoodForm()
    }
    foods.value = await request('/foods')
    ElMessage.success('个人食物已删除')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function saveCustomExercise() {
  if (!customExerciseForm.ExerciseName || !customExerciseForm.CaloriesPerMinute) {
    ElMessage.warning('请填写运动名称和每分钟消耗')
    return
  }
  try {
    const path = editingExerciseId.value ? `/exercises/${editingExerciseId.value}` : '/exercises'
    await request(path, {
      method: editingExerciseId.value ? 'PUT' : 'POST',
      body: JSON.stringify(customExerciseForm),
    })
    ElMessage.success(editingExerciseId.value ? '个人运动已更新' : '个人运动已添加')
    editingExerciseId.value = null
    Object.assign(customExerciseForm, { ExerciseName: '', CaloriesPerMinute: null })
    exercises.value = await request('/exercises')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function editCustomExercise(exercise) {
  editingExerciseId.value = exercise.ExerciseID
  Object.assign(customExerciseForm, {
    ExerciseName: exercise.ExerciseName,
    CaloriesPerMinute: exercise.CaloriesPerMinute,
  })
}

async function deleteCustomExercise(exercise) {
  if (!window.confirm(`删除个人运动「${exercise.ExerciseName}」吗？`)) {
    return
  }
  try {
    await request(`/exercises/${exercise.ExerciseID}`, { method: 'DELETE' })
    if (editingExerciseId.value === exercise.ExerciseID) {
      editingExerciseId.value = null
      Object.assign(customExerciseForm, { ExerciseName: '', CaloriesPerMinute: null })
    }
    exercises.value = await request('/exercises')
    ElMessage.success('个人运动已删除')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function saveProfile() {
  try {
    const payload = {
      ...profileForm,
      ActivityFactor: calculatedActivityFactor.value,
      TargetIntakeCalories: toNumber(profileForm.TargetIntakeCalories) || recommendedIntakeGoal.value,
      TargetExerciseCalories: toNumber(profileForm.TargetExerciseCalories) || recommendedExerciseGoal.value,
    }
    const updated = await request('/me', {
      method: 'PUT',
      body: JSON.stringify(payload),
    })
    currentUser.value = updated
    Object.assign(profileForm, normalizeProfile(updated))
    ElMessage.success('用户资料已更新')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function useRecommendedTargets() {
  profileForm.TargetIntakeCalories = recommendedIntakeGoal.value
  profileForm.TargetExerciseCalories = recommendedExerciseGoal.value
}

async function submitAiAdvice() {
  const question = aiForm.question.trim()
  if (!question) {
    ElMessage.warning('请输入想咨询的问题')
    return
  }
  aiLoading.value = true
  try {
    const plan = await request('/ai/advice', {
      method: 'POST',
      body: JSON.stringify({ question }),
    })
    aiPlans.value = [plan, ...aiPlans.value.filter((item) => item.PlanID !== plan.PlanID)]
    aiForm.question = ''
    ElMessage.success('AI 计划已生成')
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    aiLoading.value = false
  }
}

async function toggleAiTask(task) {
  try {
    const updated = await request(`/ai/tasks/${task.TaskID}`, { method: 'PATCH' })
    aiPlans.value = aiPlans.value.map((plan) => ({
      ...plan,
      Tasks: (plan.Tasks || []).map((item) => (item.TaskID === updated.TaskID ? updated : item)),
    }))
  } catch (error) {
    ElMessage.error(error.message)
  }
}

function normalizeProfile(user) {
  return {
    Gender: user.Gender || '男',
    Age: Number(user.Age || 25),
    HeightCm: toNumber(user.HeightCm || 170),
    WeightKg: toNumber(user.WeightKg || 65),
    ActivityFactor: toNumber(user.ActivityFactor || 1.4),
    TargetIntakeCalories: toNumber(user.TargetIntakeCalories || 1800),
    TargetExerciseCalories: toNumber(user.TargetExerciseCalories || 300),
  }
}

function hydrateActivityInputs(factorValue) {
  const factor = toNumber(factorValue)
  if (factor <= 1.25) {
    Object.assign(activityInput, { dailyActivity: 'sedentary', weeklyExerciseTimes: 0, exerciseMinutes: 0 })
  } else if (factor <= 1.45) {
    Object.assign(activityInput, { dailyActivity: 'standing', weeklyExerciseTimes: 2, exerciseMinutes: 30 })
  } else if (factor <= 1.65) {
    Object.assign(activityInput, { dailyActivity: 'light_labor', weeklyExerciseTimes: 3, exerciseMinutes: 45 })
  } else {
    Object.assign(activityInput, { dailyActivity: 'heavy_labor', weeklyExerciseTimes: 5, exerciseMinutes: 60 })
  }
}

function toNumber(value) {
  return Number.parseFloat(value ?? 0) || 0
}

function toDateKey(value) {
  if (!value) {
    return ''
  }
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}/.test(value)) {
    return value.slice(0, 10)
  }
  return new Date(value).toISOString().slice(0, 10)
}

function macroPercent(row) {
  if (!row.target) {
    return 0
  }
  return Math.min(100, Math.round((row.current / row.target) * 100))
}

function macroLabel(key) {
  return {
    protein: '蛋白质',
    carbs: '碳水',
    fat: '脂肪',
  }[key] || key
}

function formatDate(value) {
  const key = toDateKey(value)
  return key || '-'
}

onMounted(loadBootstrap)
</script>

<template>
  <section class="dashboard-shell" v-loading="loading">
    <!-- TODO: Replace with generated AI background asset -->
    <div class="dashboard-backdrop" aria-hidden="true"></div>

    <div v-if="!currentUser" class="login-stage glass-panel">
      <div class="logo-slot login-logo">CF</div>
      <p class="eyebrow">Private Calorie Console</p>
      <h1>{{ authMode === 'login' ? '登录后查看你的卡路里数据' : '注册你的卡路里账户' }}</h1>
      <el-segmented
        v-model="authMode"
        :options="[
          { label: '登录', value: 'login' },
          { label: '注册', value: 'register' },
        ]"
      />
      <el-input
        v-model="loginForm.username"
        size="large"
        placeholder="用户名"
      />
      <el-input
        v-model="loginForm.password"
        size="large"
        type="password"
        show-password
        placeholder="密码，至少 6 位"
        @keyup.enter="login"
      />
      <button class="gradient-cta" type="button" @click="login">
        <span class="cta-content">{{ authMode === 'login' ? '进入仪表盘' : '创建账户' }}</span>
      </button>
    </div>

    <div v-else class="dashboard-content">
      <header class="dashboard-header glass-panel">
        <div class="brand-mark">
          <div class="logo-slot">
            <span>CF</span>
          </div>
          <div>
            <p class="eyebrow">Daily Balance Console</p>
            <h1>卡路里记录与追踪</h1>
          </div>
        </div>

        <div class="header-actions">
          <button class="icon-action" type="button" @click="loadDashboard" aria-label="刷新数据">
            <el-icon><Refresh /></el-icon>
          </button>

          <button class="icon-action logout-action" type="button" @click="logout" aria-label="退出登录">
            退
          </button>

          <div class="status-pill">
            <el-icon><Timer /></el-icon>
            <span>{{ currentUser?.Username || '当前用户' }} · {{ lastSyncedAt }}</span>
          </div>
        </div>
      </header>

      <div class="bento-grid">
        <article class="metric-card glass-panel accent-blue">
          <div class="metric-head">
            <span>今日摄入</span>
            <el-icon><ForkSpoon /></el-icon>
          </div>
          <strong>{{ Math.round(todayIntake) }}</strong>
          <small>Kcal</small>
        </article>

        <article class="metric-card glass-panel accent-gold">
          <div class="metric-head">
            <span>估算热量缺口</span>
            <el-icon><Lightning /></el-icon>
          </div>
          <strong>{{ Math.round(calorieDeficit) }}</strong>
          <small>Kcal</small>
        </article>

        <article class="metric-card glass-panel accent-green">
          <div class="metric-head">
            <span>运动消耗</span>
            <el-icon><DataLine /></el-icon>
          </div>
          <strong>{{ exerciseBurn }}</strong>
          <small>Kcal</small>
        </article>

        <article class="glass-panel input-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Quick Capture</p>
              <h2>添加记录</h2>
            </div>
            <div class="mini-badge">当前用户数据</div>
          </div>

          <div class="input-grid">
            <label class="field-block">
              <span>食物</span>
              <el-select
                v-model="form.foodId"
                size="large"
                filterable
                clearable
                placeholder="搜索食物或输入分类"
              >
                <el-option-group
                  v-for="group in foodGroups"
                  :key="group.label"
                  :label="group.label"
                >
                  <el-option
                    v-for="food in group.options"
                    :key="food.FoodID"
                    :label="`${food.FoodName} / ${food.CaloriesPer100g} kcal`"
                    :value="food.FoodID"
                  />
                </el-option-group>
              </el-select>
            </label>

            <label class="field-block">
              <span>重量</span>
              <el-input
                v-model="form.weight"
                size="large"
                placeholder="输入克数"
                clearable
              >
                <template #suffix>g</template>
              </el-input>
            </label>
          </div>

          <button class="gradient-cta" type="button" @click="submitFood">
            <span class="cta-content">
              <el-icon><Plus /></el-icon>
              <span>提交记录</span>
            </span>
          </button>

          <div class="micro-hint">
            <span>触发器会校验重量并计算热量，提交后自动刷新今日数据。</span>
            <el-icon><ArrowRight /></el-icon>
          </div>
        </article>

        <article class="glass-panel exercise-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Workout Burn</p>
              <h2>运动消耗</h2>
            </div>
            <div class="mini-badge">今日 {{ Math.round(exerciseBurn) }} kcal</div>
          </div>

          <div class="input-grid">
            <label class="field-block">
              <span>运动类型</span>
              <el-select v-model="exerciseForm.exerciseId" size="large" filterable clearable placeholder="选择运动">
                <el-option
                  v-for="exercise in exercises"
                  :key="exercise.ExerciseID"
                  :label="`${exercise.ExerciseName} / ${exercise.CaloriesPerMinute} kcal`"
                  :value="exercise.ExerciseID"
                />
              </el-select>
            </label>

            <label class="field-block">
              <span>时长</span>
              <el-input v-model="exerciseForm.duration" size="large" placeholder="分钟" clearable>
                <template #suffix>min</template>
              </el-input>
            </label>
          </div>

          <button class="gradient-cta exercise-cta" type="button" @click="submitExercise">
            <span class="cta-content">
              <el-icon><Plus /></el-icon>
              <span>记录运动</span>
            </span>
          </button>
        </article>

        <article class="glass-panel dictionary-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Personal Library</p>
              <h2>个人食物与运动</h2>
            </div>
            <div class="mini-badge">系统内置不可改</div>
          </div>

          <div class="library-grid">
            <section class="library-panel">
              <h3>个人食物</h3>
              <div class="compact-form">
                <el-input v-model="customFoodForm.FoodName" size="large" placeholder="食物名称" />
                <el-input v-model="customFoodForm.FoodCategory" size="large" placeholder="分类" />
                <el-input v-model="customFoodForm.CaloriesPer100g" size="large" placeholder="每100克热量">
                  <template #suffix>kcal</template>
                </el-input>
                <el-input v-model="customFoodForm.ProteinPer100g" size="large" placeholder="蛋白质/100g">
                  <template #suffix>g</template>
                </el-input>
                <el-input v-model="customFoodForm.CarbsPer100g" size="large" placeholder="碳水/100g">
                  <template #suffix>g</template>
                </el-input>
                <el-input v-model="customFoodForm.FatPer100g" size="large" placeholder="脂肪/100g">
                  <template #suffix>g</template>
                </el-input>
                <button class="profile-save" type="button" @click="saveCustomFood">
                  {{ editingFoodId ? '更新食物' : '添加食物' }}
                </button>
              </div>
              <div class="custom-list">
                <div
                  v-for="food in customFoods"
                  :key="food.FoodID"
                  class="custom-item"
                >
                  <button class="custom-item-main" type="button" @click="editCustomFood(food)">
                    {{ food.FoodName }} · {{ food.CaloriesPer100g }} kcal
                  </button>
                  <button class="custom-delete" type="button" @click.stop="deleteCustomFood(food)">
                    删除
                  </button>
                </div>
              </div>
            </section>

            <section class="library-panel">
              <h3>个人运动</h3>
              <div class="compact-form">
                <el-input v-model="customExerciseForm.ExerciseName" size="large" placeholder="运动名称" />
                <el-input v-model="customExerciseForm.CaloriesPerMinute" size="large" placeholder="每分钟消耗">
                  <template #suffix>kcal</template>
                </el-input>
                <button class="profile-save" type="button" @click="saveCustomExercise">
                  {{ editingExerciseId ? '更新运动' : '添加运动' }}
                </button>
              </div>
              <div class="custom-list">
                <div
                  v-for="exercise in customExercises"
                  :key="exercise.ExerciseID"
                  class="custom-item"
                >
                  <button class="custom-item-main" type="button" @click="editCustomExercise(exercise)">
                    {{ exercise.ExerciseName }} · {{ exercise.CaloriesPerMinute }} kcal
                  </button>
                  <button class="custom-delete" type="button" @click.stop="deleteCustomExercise(exercise)">
                    删除
                  </button>
                </div>
              </div>
            </section>
          </div>
        </article>

        <article class="glass-panel ai-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">AI Coach</p>
              <h2>AI 饮食计划助手</h2>
            </div>
            <div class="mini-badge">{{ aiPlans.length }} 个计划</div>
          </div>

          <div class="ai-layout">
            <section class="ai-prompt-panel">
              <p class="ai-copy">
                问问 AI：我适合碳循环还是碳水渐降？系统会结合你的目标生成中文建议和可勾选任务。
              </p>
              <el-input
                v-model="aiForm.question"
                type="textarea"
                :rows="5"
                maxlength="500"
                show-word-limit
                placeholder="例如：我一周力量训练 4 次，想减脂但不想影响训练，适合碳循环吗？"
              />
              <button class="gradient-cta ai-cta" type="button" :disabled="aiLoading" @click="submitAiAdvice">
                <span class="cta-content">
                  <el-icon><Lightning /></el-icon>
                  <span>{{ aiLoading ? '生成中...' : '生成 AI 计划' }}</span>
                </span>
              </button>
            </section>

            <section class="ai-result-panel">
              <template v-if="latestAiPlan">
                <div class="ai-plan-head">
                  <div>
                    <p class="eyebrow">Latest Plan</p>
                    <h3>{{ latestAiPlan.PlanTitle }}</h3>
                  </div>
                  <div class="ai-progress">{{ aiTaskProgress }}%</div>
                </div>
                <p class="ai-question">“{{ latestAiPlan.UserQuestion }}”</p>
                <p class="ai-reply">{{ latestAiPlan.AiReply }}</p>
                <div class="macro-panel">
                  <div class="macro-panel-head">
                    <span>今日宏量进度</span>
                    <small v-if="macroTotals.MissingMacroFoodCount">
                      {{ macroTotals.MissingMacroFoodCount }} 条食物缺少营养素，统计可能偏低
                    </small>
                  </div>
                  <div class="macro-progress-list">
                    <div v-for="row in macroProgressRows" :key="row.key" class="macro-progress-row">
                      <div class="macro-progress-meta">
                        <span>{{ row.label }}</span>
                        <strong>
                          {{ row.current.toFixed(1) }}g
                          <template v-if="row.target"> / {{ row.target.toFixed(0) }}g</template>
                        </strong>
                      </div>
                      <el-progress
                        :percentage="macroPercent(row)"
                        :stroke-width="8"
                        :show-text="false"
                        :color="row.color"
                      />
                    </div>
                  </div>
                </div>
                <div class="ai-task-list">
                  <label
                    v-for="task in visibleAiTasks"
                    :key="task.TaskID"
                    class="ai-task"
                    :class="{ completed: task.IsCompleted }"
                  >
                    <el-checkbox
                      :model-value="task.IsCompleted"
                      :disabled="task.TaskType === 'macro'"
                      @change="() => toggleAiTask(task)"
                    />
                    <span>
                      <strong>{{ task.TaskTitle }}</strong>
                      <em v-if="task.TaskType === 'macro'">
                        当前 {{ toNumber(task.CurrentValue).toFixed(1) }}g / 目标 {{ toNumber(task.TargetValue).toFixed(0) }}g {{ macroLabel(task.TargetMacro) }}
                      </em>
                      <small v-if="task.TaskDetail">{{ task.TaskDetail }}</small>
                    </span>
                  </label>
                  <div v-if="latestAiTasks.length && !visibleAiTasks.length" class="ai-all-done">
                    今日 AI 宏量目标已达成，当前待办已自动隐藏。
                  </div>
                </div>
              </template>
              <div v-else class="ai-empty">
                <span>暂无 AI 计划</span>
                <p>输入你的训练频率、饮食偏好或减脂困惑，让 AI 生成第一份行动清单。</p>
              </div>
            </section>
          </div>
        </article>

        <article class="glass-panel progress-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Target Tracking</p>
              <h2>目标进度</h2>
            </div>
          </div>

          <div class="progress-stack">
            <div class="progress-orb">
              <div
                class="orb-ring"
                :style="{ background: `conic-gradient(var(--accent-mint) ${intakeProgress}%, rgba(255,255,255,0.12) 0)` }"
              >
                <div class="orb-core">
                  <span>{{ intakeProgress }}%</span>
                  <small>摄入完成度</small>
                </div>
              </div>
            </div>

            <div class="progress-list">
              <div class="progress-line">
                <div class="line-meta">
                  <span>摄入目标</span>
                  <strong>{{ Math.round(todayIntake) }}/{{ Math.round(dailyGoal) }} kcal</strong>
                </div>
                <el-progress :percentage="intakeProgress" :stroke-width="8" :show-text="false" color="#7cf4ce" />
              </div>

              <div class="progress-line">
                <div class="line-meta">
                  <span>运动目标</span>
                  <strong>{{ Math.round(exerciseBurn) }}/{{ Math.round(exerciseGoal) }} kcal</strong>
                </div>
                <el-progress :percentage="burnProgress" :stroke-width="8" :show-text="false" color="#7fcfff" />
              </div>
            </div>
          </div>
        </article>

        <article class="glass-panel profile-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Body Profile</p>
              <h2>用户资料与目标</h2>
            </div>
            <div class="mini-badge">推荐 {{ recommendedIntakeGoal }} / {{ recommendedExerciseGoal }} kcal</div>
          </div>

          <div class="profile-grid">
            <label class="field-block">
              <span>性别</span>
              <el-select v-model="profileForm.Gender" size="large">
                <el-option label="男" value="男" />
                <el-option label="女" value="女" />
              </el-select>
            </label>
            <label class="field-block">
              <span>年龄</span>
              <el-input v-model="profileForm.Age" size="large" />
            </label>
            <label class="field-block">
              <span>身高</span>
              <el-input v-model="profileForm.HeightCm" size="large">
                <template #suffix>cm</template>
              </el-input>
            </label>
            <label class="field-block">
              <span>体重</span>
              <el-input v-model="profileForm.WeightKg" size="large">
                <template #suffix>kg</template>
              </el-input>
            </label>
            <label class="field-block">
              <span>日常活动</span>
              <el-select v-model="activityInput.dailyActivity" size="large">
                <el-option
                  v-for="item in dailyActivityOptions"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </el-select>
            </label>
            <label class="field-block">
              <span>每周运动次数</span>
              <el-input v-model="activityInput.weeklyExerciseTimes" size="large">
                <template #suffix>次</template>
              </el-input>
            </label>
            <label class="field-block">
              <span>每次运动时长</span>
              <el-input v-model="activityInput.exerciseMinutes" size="large">
                <template #suffix>min</template>
              </el-input>
            </label>
            <label class="field-block">
              <span>系统估算系数</span>
              <el-input :model-value="calculatedActivityFactor" size="large" disabled />
            </label>
            <label class="field-block">
              <span>摄入目标</span>
              <el-input
                v-model="profileForm.TargetIntakeCalories"
                size="large"
                :placeholder="`${recommendedIntakeGoal} kcal`"
                clearable
              >
                <template #suffix>kcal</template>
              </el-input>
            </label>
            <label class="field-block">
              <span>运动目标</span>
              <el-input
                v-model="profileForm.TargetExerciseCalories"
                size="large"
                :placeholder="`${recommendedExerciseGoal} kcal`"
                clearable
              >
                <template #suffix>kcal</template>
              </el-input>
            </label>
            <button class="profile-save secondary-save" type="button" @click="useRecommendedTargets">使用推荐</button>
            <button class="profile-save" type="button" @click="saveProfile">保存目标</button>
          </div>
        </article>

        <article class="glass-panel trend-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Seven-Day Flow</p>
              <h2>热量趋势</h2>
            </div>
            <div class="mini-badge">近 7 天</div>
          </div>

          <div class="trend-chart">
            <svg viewBox="0 0 320 110" preserveAspectRatio="none" aria-hidden="true">
              <defs>
                <linearGradient id="sparkFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="rgba(134, 228, 255, 0.65)" />
                  <stop offset="100%" stop-color="rgba(134, 228, 255, 0)" />
                </linearGradient>
              </defs>
              <path :d="`${trendPath} L 320 110 L 0 110 Z`" fill="url(#sparkFill)" />
              <path :d="trendPath" class="spark-line" />
            </svg>
          </div>

          <div class="trend-notes">
            <span>趋势来自 DailySummary，新增记录后会自动更新。</span>
            <div class="trend-chip">
              <el-icon><DataLine /></el-icon>
              <span>实时数据</span>
            </div>
          </div>
        </article>

        <article class="glass-panel breakdown-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Nutrition Mix</p>
              <h2>摄入结构</h2>
            </div>
          </div>

          <div class="breakdown-list">
            <div v-for="item in categoryBreakdown" :key="item.label" class="breakdown-row">
              <div class="breakdown-label">
                <span class="tone-dot" :style="{ background: item.tone }"></span>
                <span>{{ item.label }}</span>
              </div>
              <div class="breakdown-meter">
                <div class="breakdown-bar" :style="{ width: `${item.value}%`, background: item.tone }"></div>
              </div>
              <strong>{{ item.value }}%</strong>
            </div>
          </div>
        </article>

        <article class="glass-panel diary-card">
          <div class="card-title-row">
            <div>
              <p class="eyebrow">Today Journal</p>
              <h2>饮食日记</h2>
            </div>
            <div class="mini-badge">{{ visibleDiaryRows.length }} 条记录</div>
          </div>

          <el-tabs v-model="activeDiaryTab" class="journal-tabs">
            <el-tab-pane label="今日记录" name="today" />
            <el-tab-pane label="历史记录" name="history" />
          </el-tabs>

          <el-table :data="visibleDiaryRows" class="diary-table" height="100%" row-key="LogID" empty-text="暂无饮食记录">
            <el-table-column label="日期" min-width="128">
              <template #default="{ row }">{{ formatDate(row.LogDate) }}</template>
            </el-table-column>
            <el-table-column prop="FoodCategory" label="分类" min-width="112" />
            <el-table-column prop="FoodName" label="食物名称" min-width="150" />
            <el-table-column prop="WeightGrams" label="重量" min-width="96">
              <template #default="{ row }">{{ toNumber(row.WeightGrams).toFixed(0) }} g</template>
            </el-table-column>
            <el-table-column prop="TotalFoodCalories" label="热量" min-width="112" align="right">
              <template #default="{ row }">{{ toNumber(row.TotalFoodCalories).toFixed(0) }} kcal</template>
            </el-table-column>
            <el-table-column label="操作" min-width="156" align="right">
              <template #default="{ row }">
                <button class="table-action-secondary" type="button" @click="editDietLogWeight(row)">
                  改重量
                </button>
                <button class="table-action-danger" type="button" @click="deleteDietLog(row)">
                  删除
                </button>
              </template>
            </el-table-column>
          </el-table>
        </article>
      </div>
    </div>
  </section>
</template>

<style scoped>
:global(body) {
  margin: 0;
  background: #0b1218;
  font-family: "SF Pro Display", "PingFang SC", "Microsoft YaHei", sans-serif;
}

:global(.el-input__wrapper),
:global(.el-select__wrapper) {
  min-height: 46px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.12);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.08);
}

:global(.el-input__inner),
:global(.el-select__placeholder),
:global(.el-select__selected-item) {
  color: #f5f8ff;
}

:global(.el-input__inner::placeholder) {
  color: rgba(235, 242, 255, 0.48);
}

:global(.el-progress-bar__outer) {
  background: rgba(255, 255, 255, 0.08);
}

:global(.diary-table.el-table) {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  --el-table-header-bg-color: transparent;
  --el-table-border-color: rgba(255, 255, 255, 0.08);
  --el-table-row-hover-bg-color: rgba(255, 255, 255, 0.06);
  --el-table-text-color: rgba(243, 247, 255, 0.92);
  --el-table-header-text-color: rgba(211, 223, 246, 0.72);
  border-radius: 22px;
  overflow: hidden;
}

:global(.diary-table .el-table__inner-wrapper::before) {
  display: none;
}

:global(.diary-table th.el-table__cell) {
  background: transparent;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  font-weight: 650;
}

:global(.diary-table td.el-table__cell) {
  background: transparent;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}

.table-action-secondary,
.table-action-danger {
  min-height: 30px;
  border: 0;
  border-radius: 999px;
  padding: 0 12px;
  color: #fff;
  cursor: pointer;
}

.table-action-secondary {
  margin-right: 8px;
  background: rgba(124, 244, 206, 0.18);
}

.table-action-secondary:hover {
  background: rgba(124, 244, 206, 0.34);
}

.table-action-danger {
  background: rgba(255, 120, 92, 0.24);
}

.table-action-danger:hover {
  background: rgba(255, 120, 92, 0.42);
}

.dashboard-shell {
  --page-bg: #0b1218;
  --panel-bg: rgba(20, 28, 36, 0.56);
  --panel-stroke: rgba(255, 255, 255, 0.12);
  --panel-shadow: 0 24px 70px rgba(4, 9, 14, 0.42);
  --text-main: #f4f7ff;
  --text-soft: rgba(221, 230, 248, 0.72);
  --accent-blue: #86e4ff;
  --accent-mint: #7cf4ce;
  --accent-gold: #ffd173;
  --accent-coral: #ff8e9b;
  --accent-sky: #7fcfff;
  --accent-lime: #c9f56a;
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  color: var(--text-main);
  background:
    radial-gradient(circle at 18% 12%, rgba(95, 155, 178, 0.28), transparent 32%),
    radial-gradient(circle at 84% 6%, rgba(150, 190, 116, 0.18), transparent 26%),
    radial-gradient(circle at 62% 88%, rgba(255, 172, 98, 0.14), transparent 28%),
    var(--page-bg);
}

.dashboard-backdrop {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(160deg, rgba(6, 10, 16, 0.18), rgba(8, 17, 31, 0.76)),
    url("data:image/svg+xml,%3Csvg width='180' height='180' viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' stroke='rgba(255,255,255,0.045)' stroke-width='1'%3E%3Cpath d='M0 90h180M90 0v180'/%3E%3Ccircle cx='90' cy='90' r='42'/%3E%3C/g%3E%3C/svg%3E");
  background-size: cover, 180px 180px;
  opacity: 0.94;
}

.dashboard-content {
  position: relative;
  z-index: 1;
  width: min(1380px, calc(100% - 40px));
  margin: 0 auto;
  padding: 28px 0 36px;
}

.glass-panel {
  backdrop-filter: blur(15px);
  background: var(--panel-bg);
  border: 1px solid var(--panel-stroke);
  box-shadow: var(--panel-shadow);
  border-radius: 28px;
  transition: all 0.3s ease;
}

.glass-panel:hover {
  transform: translateY(-6px);
  box-shadow: 0 28px 80px rgba(4, 9, 14, 0.5);
}

.dashboard-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 22px 26px;
  margin-bottom: 18px;
}

.brand-mark,
.header-actions,
.status-pill,
.mini-badge,
.trend-chip,
.cta-content {
  display: flex;
  align-items: center;
}

.brand-mark {
  gap: 16px;
}

.header-actions {
  justify-content: flex-end;
  gap: 12px;
  flex-wrap: wrap;
}

.logo-slot {
  display: grid;
  place-items: center;
  width: 68px;
  height: 68px;
  border-radius: 22px;
  background: linear-gradient(145deg, rgba(255, 255, 255, 0.22), rgba(255, 255, 255, 0.05));
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: rgba(255, 255, 255, 0.78);
  font-size: 18px;
  font-weight: 800;
}

.user-select {
  width: 150px;
}

.icon-action {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 16px;
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.08);
  cursor: pointer;
}

.logout-action {
  font-weight: 800;
}

.login-stage {
  position: relative;
  z-index: 1;
  display: grid;
  gap: 18px;
  width: min(460px, calc(100% - 36px));
  margin: 12vh auto 0;
  padding: 34px;
}

.login-stage h1 {
  margin: 0;
  font-size: 34px;
}

.login-logo {
  width: 78px;
  height: 78px;
}

.eyebrow {
  margin: 0 0 8px;
  color: var(--text-soft);
  font-size: 12px;
  letter-spacing: 0;
  text-transform: uppercase;
}

.dashboard-header h1,
.card-title-row h2 {
  margin: 0;
  letter-spacing: 0;
}

.dashboard-header h1 {
  font-size: 42px;
  font-weight: 780;
}

.status-pill,
.mini-badge,
.trend-chip {
  gap: 8px;
  min-height: 38px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: rgba(255, 255, 255, 0.08);
  color: var(--text-soft);
}

.bento-grid {
  display: grid;
  grid-template-columns: repeat(12, minmax(0, 1fr));
  gap: 18px;
}

.metric-card,
.input-card,
.exercise-card,
.dictionary-card,
.ai-card,
.progress-card,
.trend-card,
.breakdown-card,
.profile-card,
.diary-card {
  padding: 24px;
}

.metric-card {
  grid-column: span 4;
  position: relative;
  overflow: hidden;
}

.metric-card::after {
  content: "";
  position: absolute;
  inset: auto -36px -42px auto;
  width: 140px;
  height: 140px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.18), transparent 70%);
}

.metric-head,
.card-title-row,
.line-meta,
.trend-notes,
.micro-hint {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.metric-head {
  color: var(--text-soft);
}

.metric-card strong {
  display: block;
  margin-top: 20px;
  font-size: 58px;
  line-height: 1;
  font-weight: 840;
}

.metric-card small {
  display: block;
  margin-top: 10px;
  color: var(--text-soft);
  font-size: 14px;
}

.accent-blue {
  background: linear-gradient(180deg, rgba(34, 66, 84, 0.7), rgba(20, 28, 36, 0.54));
}

.accent-gold {
  background: linear-gradient(180deg, rgba(85, 68, 32, 0.66), rgba(20, 28, 36, 0.54));
}

.accent-green {
  background: linear-gradient(180deg, rgba(30, 78, 66, 0.66), rgba(20, 28, 36, 0.54));
}

.input-card {
  grid-column: span 5;
}

.exercise-card {
  grid-column: span 4;
}

.dictionary-card {
  grid-column: span 12;
}

.ai-card {
  grid-column: span 9;
}

.progress-card {
  grid-column: span 3;
}

.trend-card {
  grid-column: span 4;
}

.breakdown-card {
  grid-column: span 3;
}

.profile-card {
  grid-column: span 5;
}

.diary-card {
  grid-column: span 12;
  min-height: 440px;
}

.card-title-row {
  align-items: flex-start;
  margin-bottom: 24px;
}

.card-title-row h2 {
  font-size: 24px;
  font-weight: 740;
}

.input-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr);
  gap: 16px;
}

.profile-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.library-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18px;
}

.library-panel {
  min-width: 0;
  padding: 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.06);
}

.library-panel h3 {
  margin: 0 0 14px;
  font-size: 18px;
}

.compact-form {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 10px;
}

.library-panel:nth-child(2) .compact-form {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.custom-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.custom-item {
  min-height: 32px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 999px;
  color: var(--text-soft);
  background: rgba(255, 255, 255, 0.07);
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 10px;
  cursor: pointer;
}

.custom-item-main,
.custom-delete {
  border: 0;
  color: inherit;
  background: transparent;
  cursor: pointer;
}

.custom-delete {
  min-height: 24px;
  border-radius: 999px;
  padding: 0 8px;
  color: #ffb6a6;
  background: rgba(255, 120, 92, 0.12);
}

.custom-delete:hover {
  color: #fff;
  background: rgba(255, 120, 92, 0.32);
}

.ai-layout {
  display: grid;
  grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.15fr);
  gap: 18px;
}

.ai-prompt-panel,
.ai-result-panel {
  min-width: 0;
  padding: 18px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.06);
}

.ai-copy {
  margin: 0 0 16px;
  color: var(--text-soft);
  line-height: 1.8;
}

.ai-cta {
  margin-top: 14px;
}

.ai-plan-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 12px;
}

.ai-plan-head h3 {
  margin: 0;
  font-size: 20px;
}

.ai-progress {
  display: grid;
  place-items: center;
  width: 54px;
  height: 54px;
  border-radius: 18px;
  color: #07131f;
  font-weight: 820;
  background: linear-gradient(135deg, var(--accent-mint), var(--accent-gold));
}

.ai-question,
.ai-reply {
  margin: 0;
  color: var(--text-soft);
  line-height: 1.75;
}

.ai-question {
  margin-bottom: 10px;
  color: rgba(255, 255, 255, 0.52);
}

.ai-task-list {
  display: grid;
  gap: 10px;
  margin-top: 16px;
}

.ai-task {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr);
  gap: 10px;
  align-items: flex-start;
  padding: 12px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.07);
  border: 1px solid rgba(255, 255, 255, 0.08);
  transition: all 0.2s ease;
}

.ai-task.completed {
  background: rgba(124, 244, 206, 0.12);
  border-color: rgba(124, 244, 206, 0.24);
}

.ai-task strong,
.ai-task small {
  display: block;
}

.ai-task strong {
  color: var(--text-main);
}

.ai-task.completed strong {
  text-decoration: line-through;
  color: rgba(244, 247, 255, 0.62);
}

.ai-task small {
  margin-top: 4px;
  color: var(--text-soft);
  line-height: 1.6;
}

.ai-task em {
  display: block;
  margin-top: 4px;
  color: var(--accent-mint);
  font-size: 12px;
  font-style: normal;
}

.macro-panel {
  margin-top: 16px;
  padding: 14px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.055);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.macro-panel-head,
.macro-progress-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.macro-panel-head {
  align-items: flex-start;
  margin-bottom: 12px;
  color: var(--text-main);
  font-weight: 760;
}

.macro-panel-head small {
  max-width: 240px;
  color: #ffcf9d;
  font-weight: 500;
  text-align: right;
}

.macro-progress-list {
  display: grid;
  gap: 12px;
}

.macro-progress-meta {
  align-items: center;
  margin-bottom: 6px;
  color: var(--text-soft);
  font-size: 13px;
}

.macro-progress-meta strong {
  color: var(--text-main);
}

.ai-all-done {
  padding: 14px;
  border-radius: 18px;
  color: #0c1a16;
  font-weight: 760;
  text-align: center;
  background: linear-gradient(135deg, rgba(124, 244, 206, 0.9), rgba(255, 209, 115, 0.86));
}

.ai-empty {
  display: grid;
  place-items: center;
  min-height: 260px;
  text-align: center;
  color: var(--text-soft);
}

.ai-empty span {
  color: var(--text-main);
  font-size: 20px;
  font-weight: 760;
}

.ai-empty p {
  max-width: 360px;
  margin: 10px auto 0;
  line-height: 1.8;
}

.field-block {
  display: flex;
  flex-direction: column;
  gap: 10px;
  color: var(--text-soft);
  font-size: 14px;
}

.gradient-cta {
  position: relative;
  overflow: hidden;
  width: 100%;
  min-height: 54px;
  margin-top: 18px;
  border: 0;
  border-radius: 18px;
  color: #07131f;
  cursor: pointer;
  background: linear-gradient(135deg, #8ee8ff, #8bf1ba);
  box-shadow: 0 14px 40px rgba(115, 231, 203, 0.34);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.gradient-cta:hover {
  transform: translateY(-2px);
  box-shadow: 0 18px 48px rgba(115, 231, 203, 0.42);
}

.exercise-cta {
  background: linear-gradient(135deg, #ffd173, #ff9a7b);
  box-shadow: 0 14px 40px rgba(255, 176, 98, 0.28);
}

.profile-save {
  min-height: 46px;
  align-self: end;
  border: 0;
  border-radius: 18px;
  color: #07131f;
  cursor: pointer;
  background: linear-gradient(135deg, #8ee8ff, #c9f56a);
  font-weight: 760;
}

.secondary-save {
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.1);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.12);
}

.cta-content {
  position: relative;
  z-index: 1;
  justify-content: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 760;
}

.gradient-cta :deep(.ripple),
.gradient-cta .ripple {
  position: absolute;
  border-radius: 50%;
  transform: scale(0);
  background: rgba(255, 255, 255, 0.45);
  animation: ripple-burst 0.7s ease-out;
  pointer-events: none;
}

.micro-hint,
.trend-notes {
  margin-top: 18px;
  color: var(--text-soft);
  font-size: 14px;
}

.progress-stack,
.progress-list,
.breakdown-list {
  display: grid;
  gap: 16px;
}

.progress-orb {
  display: flex;
  justify-content: center;
}

.orb-ring {
  display: grid;
  place-items: center;
  width: 164px;
  aspect-ratio: 1;
  border-radius: 50%;
  padding: 16px;
}

.orb-core {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background: rgba(9, 17, 31, 0.82);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.06);
  text-align: center;
}

.orb-core span {
  font-size: 34px;
  font-weight: 820;
}

.orb-core small,
.line-meta span,
.breakdown-label span:last-child {
  color: var(--text-soft);
}

.trend-chart {
  height: 160px;
  padding: 18px;
  border-radius: 22px;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.06), rgba(255, 255, 255, 0.02));
}

.journal-tabs {
  margin-top: -12px;
  margin-bottom: 10px;
}

:global(.journal-tabs .el-tabs__nav-wrap::after) {
  background: rgba(255, 255, 255, 0.08);
}

:global(.journal-tabs .el-tabs__item) {
  color: rgba(221, 230, 248, 0.68);
}

:global(.journal-tabs .el-tabs__item.is-active) {
  color: #f4f7ff;
}

.trend-chart svg {
  width: 100%;
  height: 100%;
}

.spark-line {
  fill: none;
  stroke: #90eaff;
  stroke-width: 4;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.breakdown-row {
  display: grid;
  grid-template-columns: minmax(0, 110px) 1fr auto;
  align-items: center;
  gap: 12px;
}

.breakdown-label {
  display: flex;
  align-items: center;
  gap: 8px;
}

.tone-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex: 0 0 auto;
}

.breakdown-meter {
  height: 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  overflow: hidden;
}

.breakdown-bar {
  height: 100%;
  border-radius: inherit;
}

@keyframes ripple-burst {
  to {
    transform: scale(4);
    opacity: 0;
  }
}

@media (max-width: 1200px) {
  .metric-card {
    grid-column: span 6;
  }

  .input-card,
  .exercise-card,
  .dictionary-card,
  .ai-card,
  .diary-card,
  .profile-card,
  .trend-card {
    grid-column: span 12;
  }

  .progress-card,
  .breakdown-card {
    grid-column: span 6;
  }
}

@media (max-width: 768px) {
  .dashboard-content {
    width: min(100% - 24px, 100%);
    padding: 18px 0 28px;
  }

  .dashboard-header {
    flex-direction: column;
    align-items: flex-start;
    padding: 20px;
  }

  .dashboard-header h1 {
    font-size: 30px;
  }

  .header-actions,
  .user-select {
    width: 100%;
  }

  .metric-card,
  .input-card,
  .exercise-card,
  .dictionary-card,
  .ai-card,
  .progress-card,
  .trend-card,
  .breakdown-card,
  .profile-card,
  .diary-card {
    grid-column: span 12;
    padding: 20px;
  }

  .input-grid,
  .profile-grid,
  .library-grid,
  .ai-layout,
  .compact-form,
  .breakdown-row {
    grid-template-columns: 1fr;
  }
}
</style>
