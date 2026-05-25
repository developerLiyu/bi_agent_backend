# P03 - SQL 确认与编辑面板

## 参考来源

- `02-业务流程说明/01-智能问答主流程.md` - 步骤 6-8：SQL 展示与确认流程
- `02-业务流程说明/02-多轮追问流程.md` - 步骤 7-8：追问中的 SQL 确认
- `03-技术栈说明.md` - API 路径注册表（POST /api/conversations/{id}/confirm）、前端技术基线（highlight.js）

## 对应业务场景

AI 生成 SQL 后，工作流暂停等待用户确认（Human-in-the-Loop 机制）。系统在对话消息中嵌入一个 SQL 确认面板，展示 AI 生成的 SQL 语句（语法高亮），用户可以查看、编辑修改，然后点击"确认执行"或"取消"。确认后系统恢复 LangGraph 工作流，执行 SQL 返回结果。

这是 BI-Agent 安全机制的核心环节：**任何 SQL 都不会自动执行，必须经过用户确认**。

对应模块：M4（人机协同）、M2（NL2SQL）

组件路径：`src/components/chat/SqlConfirmPanel.vue`

## 页面结构草图（Wireframe）

```
+======================================================================+
|  AI 消息气泡                                                          |
|                                                                      |
|  我为您生成了以下 SQL 查询，请确认后执行：                                |
|                                                                      |
|  +------------------------------------------------------------------+|
|  |  SQL 确认面板                                                      ||
|  |  +--------------------------------------------------------------+||
|  |  |  [查看模式] [编辑模式]                     [复制 SQL]            |||
|  |  +--------------------------------------------------------------+||
|  |  |                                                              |||
|  |  |  SELECT p.name AS 产品名称,                                    |||
|  |  |         SUM(o.amount) AS 销售总额                              |||
|  |  |  FROM products p                                              |||
|  |  |  JOIN orders o ON p.id = o.product_id                         |||
|  |  |  WHERE o.order_date >= '2025-01-01'                           |||
|  |  |    AND o.order_date < '2025-02-01'                            |||
|  |  |  GROUP BY p.name                                              |||
|  |  |  ORDER BY 销售总额 DESC                                       |||
|  |  |  LIMIT 10                                                     |||
|  |  |                                                              |||
|  |  +--------------------------------------------------------------+||
|  |                                                                  ||
|  |  安全提示：此 SQL 仅包含 SELECT 查询，已通过安全校验                  ||
|  |                                                                  ||
|  |  +------------------------+    +------------------------+        ||
|  |  |     ✓ 确认执行          |    |       ✗ 取消            |        ||
|  |  +------------------------+    +------------------------+        ||
|  +------------------------------------------------------------------+|
|                                                                      |
+======================================================================+

编辑模式下的 SQL 区域：

+----------------------------------------------------------------------+
|  [查看模式*] [编辑模式]                       [复制 SQL]               |
|  +--------------------------------------------------------------+   |
|  |  SELECT p.name AS 产品名称,                                    |   |
|  |         SUM(o.amount) AS 销售总额                              |   |
|  |  FROM products p                                              |   |
|  |  JOIN orders o ON p.id = o.product_id                         |   |
|  |  WHERE o.order_date >= '2025-01-01'                           |   |
|  |    AND o.order_date < '2025-02-01'                            |   |
|  |  GROUP BY p.name                                              |   |
|  |  ORDER BY 销售总额 DESC                                       |   |
|  |  LIMIT 20  <-- 用户修改了 LIMIT                                |   |
|  +--------------------------------------------------------------+   |
|  (文本域，可自由编辑 SQL)                                              |
|                                                                      |
|  +------------------------+    +------------------------+            |
|  |     ✓ 确认执行          |    |       ✗ 取消            |            |
|  +------------------------+    +------------------------+            |
+----------------------------------------------------------------------+

执行中状态：

+----------------------------------------------------------------------+
|  +--------------------------------------------------------------+   |
|  |  [SQL 代码区域 - 只读]                                        |   |
|  +--------------------------------------------------------------+   |
|                                                                      |
|  安全校验通过，正在执行查询...                                          |
|  [===========                      ]  执行中...                       |
|                                                                      |
|  +------------------------+                                         |
|  |     执行中...           |  (禁用状态)                              |
|  +------------------------+                                         |
+----------------------------------------------------------------------+

已取消状态：

+----------------------------------------------------------------------+
|  +--------------------------------------------------------------+   |
|  |  [SQL 代码区域 - 灰色，只读]                                   |   |
|  +--------------------------------------------------------------+   |
|                                                                      |
|  ⚠ 用户已取消此查询                                                   |
|  (按钮区域消失)                                                       |
+----------------------------------------------------------------------+
+======================================================================+
```

## 组件树

```
SqlConfirmPanel.vue
├── div.sql-confirm-panel                -- 面板容器（ElCard 样式）
│   ├── div.panel-header                 -- 顶部工具栏
│   │   ├── ElRadioGroup (v-model="mode") -- 查看/编辑切换
│   │   │   ├── ElRadioButton (value="view") 查看
│   │   │   └── ElRadioButton (value="edit") 编辑
│   │   └── ElButton (@click="copySql" :icon="DocumentCopy") 复制 SQL
│   ├── div.sql-area                     -- SQL 展示/编辑区域
│   │   ├── div.sql-view                 -- 查看模式（v-show="mode==='view'"）
│   │   │   └── pre > code (v-html)      -- highlight.js 高亮渲染
│   │   └── ElInput (v-show="mode==='edit'"          -- 编辑模式
│   │              type="textarea"
│   │              v-model="editableSql"
│   │              :rows="8"
│   │              monospace font)
│   ├── ElAlert (v-if="status==='pending'"  -- 安全提示
│   │          type="success"
│   │          :closable="false")
│   │   "此 SQL 仅包含 SELECT 查询，已通过安全校验"
│   ├── div.action-buttons               -- 操作按钮区域
│   │   ├── ElButton (type="primary"              -- 确认执行
│   │              @click="confirmSql"
│   │              :loading="executing"
│   │              :disabled="status!=='pending'")
│   │   │   确认执行
│   │   └── ElButton (@click="cancelSql"           -- 取消
│   │              :disabled="status!=='pending'")
│   │       取消
│   └── div.status-info                  -- 状态信息区域
│       ├── span.executing               -- 执行中提示 + 进度条
│       │   └── ElProgress
│       ├── span.cancelled               -- 已取消提示（ElAlert warning）
│       └── span.confirmed               -- 已确认提示（ElAlert success）
```

## 交互流程表

| 序号 | 用户操作 | 系统响应 | 涉及 API | 备注 |
|---|---|---|---|---|
| 1 | 面板首次渲染 | 默认查看模式，SQL 使用 highlight.js 高亮展示，状态为"pending" | - | SQL 通过 props 传入 |
| 2 | 用户点击"编辑"切换到编辑模式 | SQL 代码区域变为可编辑的 textarea，内容为当前 SQL | - | 字体保持等宽 |
| 3 | 用户在 textarea 中修改 SQL | editableSql 实时更新 | - | 用户可以修改任何部分，包括 LIMIT |
| 4 | 用户点击"查看"切换回查看模式 | SQL 代码区域变为高亮展示，使用修改后的 SQL | - | 保留编辑结果 |
| 5 | 用户点击"复制 SQL" | 将当前 SQL 复制到剪贴板，按钮文字短暂变为"已复制" | - | navigator.clipboard.writeText |
| 6 | 用户点击"确认执行" | 按钮显示 loading，调用确认接口 | `POST /api/conversations/{id}/confirm` | 携带最终 SQL（可能经过用户编辑） |
| 7a | 执行成功 | 面板状态变为"confirmed"，按钮区域替换为"已执行"提示 | - | 触发父组件刷新消息列表 |
| 7b | 执行失败（SQL 错误） | 面板恢复可操作状态，显示错误信息 | - | ElMessage.error 提示 |
| 7c | 执行失败（含危险操作） | 拒绝执行，提示"不允许执行非查询类 SQL" | - | 用户需修改 SQL 后重新确认 |
| 8 | 用户点击"取消" | 面板状态变为"cancelled"，显示"已取消"提示 | - | 通知父组件 |

## 接口约定

### POST /api/conversations/{id}/confirm

用户确认/编辑 SQL 后恢复工作流。

**请求体：**

```json
{
  "message_id": 2,
  "sql": "SELECT p.name AS 产品名称, SUM(o.amount) AS 销售总额 FROM products p JOIN orders o ON p.id = o.product_id WHERE o.order_date >= '2025-01-01' AND o.order_date < '2025-02-01' GROUP BY p.name ORDER BY 销售总额 DESC LIMIT 10",
  "action": "confirm"
}
```

**成功响应（200）：**

```json
{
  "code": 0,
  "data": {
    "message_id": 3,
    "role": "assistant",
    "msg_type": "result",
    "content": "根据查询结果，上个月销售额最高的产品是**产品A**，销售总额达到 **50,000 元**。",
    "sql": "SELECT p.name AS 产品名称, SUM(o.amount) AS 销售总额 FROM products p JOIN orders o ON p.id = o.product_id WHERE o.order_date >= '2025-01-01' AND o.order_date < '2025-02-01' GROUP BY p.name ORDER BY 销售总额 DESC LIMIT 10",
    "query_result": {
      "columns": ["产品名称", "销售总额"],
      "rows": [
        { "产品名称": "产品A", "销售总额": 50000 },
        { "产品名称": "产品B", "销售总额": 45000 },
        { "产品名称": "产品C", "销售总额": 38000 },
        { "产品名称": "产品D", "销售总额": 32000 },
        { "产品名称": "产品E", "销售总额": 28000 }
      ],
      "total": 5
    },
    "chart_config": {
      "chart_type": "bar",
      "x_field": "产品名称",
      "y_field": "销售总额"
    },
    "created_at": "2025-01-15T10:30:15"
  }
}
```

**拒绝响应（403 - 危险 SQL）：**

```json
{
  "code": 403,
  "message": "SQL 安全校验失败：不允许执行非查询类 SQL",
  "data": null
}
```

**执行失败响应（500）：**

```json
{
  "code": 500,
  "message": "SQL 执行失败：Table 'ecommerce.products' doesn't exist",
  "data": null
}
```

## 状态处理

| 状态 | 表现 | 处理方式 |
|---|---|---|
| pending（等待确认） | SQL 高亮展示，按钮可点击 | 默认状态 |
| editing（编辑模式） | SQL 在 textarea 中可编辑 | mode 切换 |
| executing（执行中） | 按钮 loading，禁止操作 | `executing` ref 控制 |
| confirmed（已确认） | 面板变灰，显示"已执行" | status 变量控制 |
| cancelled（已取消） | 面板变灰，显示"已取消" | status 变量控制 |
| error（执行失败） | 恢复可操作，显示错误信息 | 恢复 pending 状态 |

## Props 和 Emits

```javascript
// Props
const props = defineProps({
  sql: { type: String, required: true },       // AI 生成的 SQL
  messageId: { type: Number, required: true },  // 消息 ID
  conversationId: { type: Number, required: true } // 会话 ID
})

// Emits
const emit = defineEmits([
  'confirmed',   // 确认成功，返回结果数据
  'cancelled'    // 用户取消
])
```

## AI 生成提示词

请帮我实现一个 SQL 确认与编辑面板组件 `SqlConfirmPanel.vue`，以下是完整要求：

### 业务目标
在 BI-Agent 对话页面中，当 AI 生成 SQL 后需要用户确认才能执行。此面板嵌入在 AI 消息气泡中，展示 SQL 代码（语法高亮），支持查看/编辑模式切换，用户确认后执行 SQL，取消则放弃执行。这是 Human-in-the-Loop 安全机制的核心环节。

### 技术要求
- 使用 Vue 3 Composition API 和 `<script setup>`，只使用 JavaScript，**禁止 TypeScript**
- 使用 Element Plus 组件库（ElCard、ElRadioGroup、ElRadioButton、ElButton、ElInput、ElAlert、ElMessage、ElProgress）
- SQL 语法高亮使用 highlight.js（语言：sql）
- HTTP 请求使用已封装的 Axios 实例 `src/utils/request.js`

### 组件路径
`src/components/chat/SqlConfirmPanel.vue`

### Props
```javascript
const props = defineProps({
  sql: { type: String, required: true },        // AI 生成的 SQL 语句
  messageId: { type: Number, required: true },   // 消息 ID
  conversationId: { type: Number, required: true } // 所属会话 ID
})
```

### Emits
```javascript
const emit = defineEmits(['confirmed', 'cancelled'])
```

### 布局要求
面板使用卡片样式（白色背景，浅灰色边框，圆角 8px，内边距 16px），从上到下包含：

1. **工具栏**：左侧"查看/编辑"切换（ElRadioGroup + ElRadioButton），右侧"复制 SQL"按钮（图标按钮，使用 DocumentCopy 图标）
2. **SQL 代码区域**：
   - 查看模式：使用 `<pre><code>` 标签，通过 highlight.js 对 SQL 做语法高亮，深色背景（#1e1e1e），等宽字体，可水平滚动，代码字体 14px
   - 编辑模式：ElInput type="textarea"，等宽字体（font-family: 'Consolas, Monaco, monospace'），rows=8，手动 resize
3. **安全提示**（ElAlert type="success" :closable="false"）：显示"此 SQL 仅包含 SELECT 查询，已通过安全校验"
4. **操作按钮**：
   - "确认执行"（ElButton type="primary"）：点击调用确认接口
   - "取消"（ElButton）：点击取消，面板变为已取消状态

### 交互逻辑

1. **模式切换**：默认查看模式。点击"编辑"切换为 textarea，用户可修改 SQL。切换回"查看"时，高亮展示修改后的 SQL。
2. **复制 SQL**：点击"复制 SQL"按钮，使用 `navigator.clipboard.writeText` 复制当前 SQL，按钮文字短暂变为"已复制！"（2 秒后恢复）。
3. **确认执行**：
   - 点击后按钮显示 loading，禁止重复点击
   - 调用 `POST /api/conversations/{conversationId}/confirm`，请求体：`{ message_id: messageId, sql: editableSql.value, action: "confirm" }`
   - 成功：emit `confirmed` 事件，传递响应数据，面板变为"已执行"状态
   - 失败（403 危险 SQL）：ElMessage.error 显示错误信息，面板恢复可操作
   - 失败（500 执行错误）：ElMessage.error 显示错误信息，面板恢复可操作
4. **取消**：
   - 面板变为"已取消"状态（灰色，显示"用户已取消此查询"）
   - emit `cancelled` 事件
5. **状态管理**：使用 ref 变量管理面板状态（pending / confirmed / cancelled / executing），不同状态展示不同 UI

### 接口约定
- 确认执行：`POST /api/conversations/{id}/confirm`
- 请求：`{ message_id: int, sql: string, action: "confirm"|"reject" }`
- 成功响应：`{ code: 0, data: { message_id, role, msg_type: "result", content, sql, query_result: { columns, rows, total }, chart_config: { chart_type, x_field, y_field }, created_at } }`
- 拒绝响应（403）：`{ code: 403, message: "SQL 安全校验失败：不允许执行非查询类 SQL" }`
- 执行失败（500）：`{ code: 500, message: "SQL 执行失败：具体错误信息" }`

### API 调用封装
请在 `src/api/conversation.js` 中追加：
```javascript
export function confirmSql(conversationId, data) {
  return request.post(`/api/conversations/${conversationId}/confirm`, data)
}
```

### Mock 数据要求
开发阶段 mock confirmSql 函数，模拟 800ms 延迟后返回结果：
```javascript
// TODO: 替换为真实 API 调用
export function confirmSql(conversationId, data) {
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve({
        code: 0,
        data: {
          message_id: Date.now(),
          role: 'assistant',
          msg_type: 'result',
          content: '根据查询结果，上个月销售额最高的产品是**产品A**，销售总额达到 **50,000 元**。前十名产品销售额分布如下：',
          sql: data.sql,
          query_result: {
            columns: ['产品名称', '销售总额'],
            rows: [
              { '产品名称': '产品A', '销售总额': 50000 },
              { '产品名称': '产品B', '销售总额': 45000 },
              { '产品名称': '产品C', '销售总额': 38000 },
              { '产品名称': '产品D', '销售总额': 32000 },
              { '产品名称': '产品E', '销售总额': 28000 }
            ],
            total: 5
          },
          chart_config: { chart_type: 'bar', x_field: '产品名称', y_field: '销售总额' },
          created_at: new Date().toISOString()
        }
      })
    }, 800)
  })
}
```

### 样式要点
- SQL 查看模式区域：背景色 `#1e1e1e`，文字 `#d4d4d4`，等宽字体，padding 16px，圆角 4px，overflow-x auto
- 面板已确认状态：边框变为绿色，显示"已执行"标签
- 面板已取消状态：整体透明度降低，边框变为灰色
- highlight.js 主题：使用 `github-dark` 或 `vs2015` 主题
