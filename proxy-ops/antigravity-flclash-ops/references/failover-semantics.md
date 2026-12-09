# 分组类型与「粘性」语义（Mihomo / Clash Verge Rev）

> 本文纠正一个高频误解：**`故障转移`（fallback）并不等于「挂了才切、恢复不回切」**。真正具备粘性的是 `url-test` + `tolerance`。

---

## 1. 四种组的真实行为

| Clash `type` | Clash Verge 显示 | 选路逻辑 | 节点恢复后 |
|---|---|---|---|
| `select` | 手动选择 | 固定用户选中的节点 | 不自动变化 |
| `url-test` | **自动选择** | 取延迟最低者，但受 `tolerance` 约束 | 仅在满足容差条件时切换 |
| `fallback` | **故障转移** | 按顺序取**第一个存活**节点 | **立刻切回**排在前面的节点 |
| `load-balance` | 负载均衡 | 按策略分散 | 不适用 |

**命名必须与 `type` 一致。** 把 `url-test` 组命名为「故障转移」是最常见的误解来源——界面显示的徽标是「自动选择」，名字却写着「故障转移」，两者长期冲突。

---

## 2. `url-test` 的切换判定（源码级）

`mihomo/adapter/outboundgroup/urltest.go`：

```go
if u.fastNode == nil || fastNotExist ||
   !u.fastNode.AliveForTestUrl(u.testUrl) ||
   u.fastNode.LastDelayForTestUrl(u.testUrl) > fast.LastDelayForTestUrl(u.testUrl)+u.tolerance {
    u.fastNode = fast
}
```

即：**只有「当前节点延迟 > 最优节点延迟 + tolerance」才切换**，不是「谁快用谁」。

| `tolerance` | 行为 | 适用 |
|---|---|---|
| `0` | 谁快用谁，1ms 也切 | 追求最低延迟，可接受频繁换 IP |
| `200`–`300` | 明显更快才切 | 一般浏览 |
| `5000` | 实际等价于「只在当前节点失效时切换」 | 登录态、AI、支付等需要稳定出口 |

因为典型节点延迟在 100–300ms，`tolerance: 5000` 意味着**永远不会因为「别的节点更快」而切换**，也**不会在原节点恢复后切回**（回切同样要求当前节点慢 5000ms 以上）。

补充：`url-test` 组还支持手动固定（API `PUT /proxies/{group}` 写入 `selected`）。手动固定后，只要该节点存活就优先使用，优先级高于延迟择优。

---

## 3. `fallback` 为什么不能用于需要稳定 IP 的场景

`fallback` 每次评估都按顺序找第一个存活节点，**没有任何粘滞状态**。

实测（隔离内核，`interval: 5`、`max-failed-times: 1`，A 为可控本地代理、B 为真实节点）：

| 阶段 | 组内 `now` |
|---|---|
| 初始 | A |
| 关闭 A（模拟故障） | 3 秒内 → B |
| 重新开启 A（模拟恢复） | 3 秒内 → **A（切回）** |

生产参数下（`interval: 60`、`max-failed-times: 2`）表现是：判死约 120 秒、判活仅需一次探测（≤60 秒）。**判定不对称**——切走慢、切回快，正是 IP 乒乓震荡的成因。

---

## 4. 检测窗口计算

```
最长切走时间 ≈ interval × max-failed-times
```

| 配置 | 最长切走 | 说明 |
|---|---|---|
| `300 × 2` | 10 分钟 | 移动端省电可接受，桌面偏慢 |
| `240 × 2` | 8 分钟 | 与「不要 10–15 分钟才切」的目标仍有差距 |
| `60 × 2` | **约 2 分钟** | 桌面推荐 |
| `60 × 1` | 约 1 分钟 | 更激进，弱网下可能误判 |

`lazy: true` 时只探测**当前正在使用的组**，`interval: 60` 的额外流量可忽略。

---

## 5. 推荐配置

```yaml
type: url-test
url: https://www.gstatic.com/generate_204
expected-status: "204"
interval: 60
timeout: 3000
tolerance: 5000
max-failed-times: 2
lazy: true
```

组名建议写成 `🇸🇬 新加坡 · 自动选择`，而不是 `… · 故障转移`。

---

## 6. 常见误判清单

1. 「`fallback` 就是挂了才切」→ 错，恢复即回切。
2. 「`url-test` 一定选最快的」→ 错，`tolerance` 会阻止小幅更优的切换。
3. 「组名叫故障转移，所以它是 fallback」→ 错，看 `type` 而不是看名字。
4. 「缩短 `interval` 就能更快切换」→ 对，但同时要保证 `max-failed-times` 与 `timeout` 匹配，否则弱网误判。
5. 「`fallback` 顺序把最稳的放第一就行」→ 只能缓解，无法消除回切震荡。
