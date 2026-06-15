import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './theme.css'
import CalorieDashboard from './CalorieDashboard.vue'

const app = createApp(CalorieDashboard)

app.use(ElementPlus)
app.mount('#app')

