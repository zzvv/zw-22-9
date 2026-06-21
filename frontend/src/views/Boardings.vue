<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="openDialog()">登记入住</el-button>
      <el-select v-model="filterStatus" placeholder="状态" clearable style="width: 120px; margin-left: 12px;">
        <el-option label="入住中" value="checked_in" />
        <el-option label="已退房" value="checked_out" />
      </el-select>
    </div>
    <el-table :data="filteredList" size="small" border>
      <el-table-column prop="pet.name" label="宠物" width="100" />
      <el-table-column prop="pet.owner.name" label="主人" width="100" />
      <el-table-column prop="kennel.code" label="笼位" width="100" />
      <el-table-column prop="check_in" label="入住时间" width="160">
        <template #default="{ row }">{{ fmtDate(row.check_in) }}</template>
      </el-table-column>
      <el-table-column prop="check_out" label="退房时间" width="160">
        <template #default="{ row }">{{ fmtDate(row.check_out) }}</template>
      </el-table-column>
      <el-table-column prop="daily_fee" label="日费" width="80" />
      <el-table-column label="住宿费" width="90">
        <template #default="{ row }">{{ calcBaseFee(row) }}</template>
      </el-table-column>
      <el-table-column label="附加费" width="80">
        <template #default="{ row }">
          <span :class="{ 'text-green': row.extra_fee > 0 }">{{ row.extra_fee || 0 }}</span>
        </template>
      </el-table-column>
      <el-table-column label="减免" width="80">
        <template #default="{ row }">
          <span :class="{ 'text-red': row.discount_fee > 0 }">{{ row.discount_fee || 0 }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="total_fee" label="应收总额" width="100" />
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'checked_in' ? 'success' : 'info'" size="small">{{ row.status === 'checked_in' ? '入住中' : '已退房' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button size="small" text v-if="row.status === 'checked_in'" @click="openCheckoutDialog(row)">退房结算</el-button>
          <el-button size="small" text v-if="row.status === 'checked_out'" @click="openDetailDialog(row)">费用明细</el-button>
          <el-button size="small" text type="danger" @click="remove(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="登记入住" width="520px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="宠物">
          <el-select v-model="form.pet_id" filterable style="width: 100%">
            <el-option v-for="p in pets" :key="p.id" :label="p.name + ' - ' + p.owner?.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="笼位">
          <el-select v-model="form.kennel_id" filterable style="width: 100%">
            <el-option v-for="k in availableKennels" :key="k.id" :label="k.code + ' - ' + sizeText(k.size)" :value="k.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="入住时间">
          <el-date-picker v-model="form.check_in" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="预计退房">
          <el-date-picker v-model="form.check_out" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" style="width: 100%" />
        </el-form-item>
        <el-form-item label="日费"><el-input-number v-model="form.daily_fee" :min="0" :precision="2" style="width: 100%" /></el-form-item>
        <el-form-item label="备注"><el-input v-model="form.remark" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="checkoutDialogVisible" title="退房结算" width="600px">
      <el-descriptions :column="2" border size="small" style="margin-bottom: 16px;">
        <el-descriptions-item label="宠物">{{ checkoutRow?.pet?.name }}</el-descriptions-item>
        <el-descriptions-item label="笼位">{{ checkoutRow?.kennel?.code }}</el-descriptions-item>
        <el-descriptions-item label="入住时间">{{ fmtDate(checkoutRow?.check_in) }}</el-descriptions-item>
        <el-descriptions-item label="入住天数">{{ calcDays(checkoutRow) }} 天</el-descriptions-item>
        <el-descriptions-item label="日费">{{ checkoutRow?.daily_fee }}</el-descriptions-item>
        <el-descriptions-item label="住宿费">{{ calcBaseFee(checkoutRow) }}</el-descriptions-item>
      </el-descriptions>

      <div style="margin-bottom: 8px; font-weight: bold;">附加项</div>
      <el-table :data="checkoutExtras" size="small" border style="margin-bottom: 12px;">
        <el-table-column prop="name" label="名称" width="160">
          <template #default="{ row }">
            <el-input v-model="row.name" size="small" placeholder="项目名称" />
          </template>
        </el-table-column>
        <el-table-column prop="kind" label="类型" width="120">
          <template #default="{ row }">
            <el-select v-model="row.kind" size="small">
              <el-option label="附加费" value="charge" />
              <el-option label="减免" value="discount" />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column prop="amount" label="金额" width="120">
          <template #default="{ row }">
            <el-input-number v-model="row.amount" size="small" :min="0" :precision="2" :controls="false" style="width: 100%" />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="70">
          <template #default="{ $index }">
            <el-button size="small" text type="danger" @click="checkoutExtras.splice($index, 1)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-button size="small" @click="checkoutExtras.push({ name: '', kind: 'charge', amount: 0 })">+ 添加附加项</el-button>

      <el-descriptions :column="1" border size="small" style="margin-top: 16px;">
        <el-descriptions-item label="住宿费">{{ calcBaseFee(checkoutRow) }}</el-descriptions-item>
        <el-descriptions-item label="附加费合计">{{ checkoutExtraTotal }}</el-descriptions-item>
        <el-descriptions-item label="减免合计">{{ checkoutDiscountTotal }}</el-descriptions-item>
        <el-descriptions-item label="应收总额">
          <span style="font-weight: bold; font-size: 16px; color: #e6a23c;">{{ calcCheckoutTotal }}</span>
        </el-descriptions-item>
      </el-descriptions>

      <template #footer>
        <el-button @click="checkoutDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="doCheckout">确认退房</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="detailDialogVisible" title="费用明细" width="520px">
      <el-descriptions :column="2" border size="small" style="margin-bottom: 16px;">
        <el-descriptions-item label="宠物">{{ detailRow?.pet?.name }}</el-descriptions-item>
        <el-descriptions-item label="笼位">{{ detailRow?.kennel?.code }}</el-descriptions-item>
        <el-descriptions-item label="入住时间">{{ fmtDate(detailRow?.check_in) }}</el-descriptions-item>
        <el-descriptions-item label="退房时间">{{ fmtDate(detailRow?.check_out) }}</el-descriptions-item>
        <el-descriptions-item label="入住天数">{{ calcDays(detailRow) }} 天</el-descriptions-item>
        <el-descriptions-item label="日费">{{ detailRow?.daily_fee }}</el-descriptions-item>
      </el-descriptions>

      <div style="margin-bottom: 8px; font-weight: bold;">住宿费</div>
      <div style="padding: 4px 0 12px; color: #606266;">{{ detailRow?.daily_fee || 0 }} × {{ calcDays(detailRow) }} 天 = {{ calcBaseFee(detailRow) }}</div>

      <div v-if="detailExtras.length" style="margin-bottom: 8px; font-weight: bold;">附加项明细</div>
      <el-table v-if="detailExtras.length" :data="detailExtras" size="small" border style="margin-bottom: 12px;">
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="kind" label="类型" width="80">
          <template #default="{ row }">
            <el-tag :type="row.kind === 'charge' ? 'success' : 'danger'" size="small">{{ row.kind === 'charge' ? '附加费' : '减免' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="amount" label="金额" width="100" />
        <el-table-column prop="remark" label="备注" />
      </el-table>

      <el-descriptions :column="1" border size="small">
        <el-descriptions-item label="住宿费">{{ calcBaseFee(detailRow) }}</el-descriptions-item>
        <el-descriptions-item label="附加费合计">{{ detailRow?.extra_fee || 0 }}</el-descriptions-item>
        <el-descriptions-item label="减免合计">{{ detailRow?.discount_fee || 0 }}</el-descriptions-item>
        <el-descriptions-item label="应收总额">
          <span style="font-weight: bold; font-size: 16px; color: #e6a23c;">{{ detailRow?.total_fee || 0 }}</span>
        </el-descriptions-item>
      </el-descriptions>

      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listBoardings, createBoarding, checkoutBoarding, deleteBoarding, listBoardingExtras } from '../api/boarding.js'
import { listPets } from '../api/pet.js'
import { listKennels } from '../api/kennel.js'

const list = ref([])
const pets = ref([])
const kennels = ref([])
const filterStatus = ref('')
const dialogVisible = ref(false)
const form = ref({})

const checkoutDialogVisible = ref(false)
const checkoutRow = ref(null)
const checkoutExtras = ref([])

const detailDialogVisible = ref(false)
const detailRow = ref(null)
const detailExtras = ref([])

const filteredList = computed(() => {
  if (!filterStatus.value) return list.value
  return list.value.filter(b => b.status === filterStatus.value)
})

const availableKennels = computed(() => kennels.value.filter(k => k.status === 'available'))

const checkoutExtraTotal = computed(() => checkoutExtras.value.filter(e => e.kind === 'charge').reduce((s, e) => s + (e.amount || 0), 0))
const checkoutDiscountTotal = computed(() => checkoutExtras.value.filter(e => e.kind === 'discount').reduce((s, e) => s + (e.amount || 0), 0))
const calcCheckoutTotal = computed(() => {
  const base = Number(calcBaseFee(checkoutRow.value)) || 0
  return (base + checkoutExtraTotal.value - checkoutDiscountTotal.value).toFixed(2)
})

function sizeText(s) {
  const map = { small: '小型', medium: '中型', large: '大型' }
  return map[s] || s
}
function fmtDate(d) {
  if (!d) return '-'
  return d.split('T').join(' ')
}
function calcDays(row) {
  if (!row || !row.check_in) return 0
  const out = row.check_out || new Date().toISOString()
  return Math.max(1, Math.ceil((new Date(out) - new Date(row.check_in)) / 86400000))
}
function calcBaseFee(row) {
  if (!row) return '0.00'
  return (Number(row.daily_fee || 0) * calcDays(row)).toFixed(2)
}

async function load() {
  list.value = await listBoardings()
  pets.value = await listPets()
  kennels.value = await listKennels()
}

function openDialog() {
  form.value = { check_in: new Date().toISOString().slice(0, 19), daily_fee: 0 }
  dialogVisible.value = true
}

async function submit() {
  await createBoarding(form.value)
  dialogVisible.value = false
  await load()
}

function openCheckoutDialog(row) {
  checkoutRow.value = row
  checkoutExtras.value = []
  checkoutDialogVisible.value = true
}

async function doCheckout() {
  const extras = checkoutExtras.value.filter(e => e.name && e.amount > 0)
  await checkoutBoarding(checkoutRow.value.id, extras)
  checkoutDialogVisible.value = false
  ElMessage.success('退房结算完成')
  await load()
}

async function openDetailDialog(row) {
  detailRow.value = row
  detailExtras.value = await listBoardingExtras(row.id)
  detailDialogVisible.value = true
}

async function remove(id) {
  await ElMessageBox.confirm('确认删除该寄养记录？', '提示', { type: 'warning' })
  await deleteBoarding(id)
  await load()
}

onMounted(load)
</script>

<style scoped>
.toolbar { margin-bottom: 12px; }
.text-green { color: #67c23a; }
.text-red { color: #f56c6c; }
</style>
