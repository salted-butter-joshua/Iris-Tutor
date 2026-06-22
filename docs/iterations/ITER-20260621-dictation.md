---
iteration:
  id: ITER-20260621-dictation
  project: Iris English Teacher
  version_target: V3.0
  generated_at: "2026-06-21T18:00:00Z"
  status: proposed
parent:
  ref: ITER-20260619-four-skills
  relation: extends-listening
gates:
  phase1_review: pending
  phase2_design: pending
  implementation: blocked-on-review
trace:
  - req: REQ-V3-001
    rec: [REC-FEAT-DICT, REC-DATA-CORPUS]
    upg: [UPG-FEAT-DICT, UPG-DATA-INGEST]
    des: [DES-DICT-PLUGIN, DES-DICT-GRADE, DES-DICT-UI]
  - req: REQ-V3-002
    rec: [REC-FEAT-DICT-DIFF]
    upg: [UPG-FEAT-DICT-DIFF]
    des: [DES-DICT-GRADE]
---

# 迭代评审包 · V3 真人音频听写(Dictation)

## 用户原始诉求

> 参考 https://dailydictation.com/exercises 的内容。
> "为什么这块总是改不好" —— 不要 TTS 合成,要真人语料 + 听写交互。

诉求拆解:

- **REQ-V3-001** 听力练习引入**真人录音 + 逐句听写**(对照标准 transcript 输入文字),
  替代/补充当前的 LLM 出题 + Kokoro 合成。
- **REQ-V3-002** 提交后**词级反馈**:哪个词错/漏/多,可视化标红 + 进错题本走 SRS。

## 执行摘要

V3.0 引入 `DictationPlugin` 作为听力子能力(`skill=listening` 复用,通过
`item.source` 区分),不调 LLM 出题、不调 Kokoro 合成,纯**离线灌库 + 在线检索**。
评分确定性(归一化 + 词级 diff + WER),与既有"判分=代码算"铁律一致。

## 设计选型(关键决策)

### REC-FEAT-DICT · 题型定位
**新增 `DictationPlugin`,不创建新 Skill。** 复用 `Skill.listening`,通过
`items.source ∈ {'generated','dictation'}` 路由:
- 现有 `ListeningPlugin`:LLM 出题 + Kokoro,适合**理解题**;
- 新 `DictationPlugin`:真人音频 + 逐句听写,适合**精听**。

理由:产品上"听"是一个入口,后台两条数据来源;能力值(Elo)共用一份。

### REC-DATA-CORPUS · 音频来源(取舍)

| 源 | 许可 | 真人 | 难度梯度 | 入库工作量 | 评 |
|---|---|---|---|---|---|
| **Mozilla Common Voice** | CC0 | ✅ 多口音志愿者 | 短句、可控 | 中(已切好的句子 + transcript)| **首选** |
| **LibriSpeech** | CC-BY 4.0 | ✅ 有声书朗读者 | 中长句、偏书面 | 低(已对齐) | **次选** |
| TED-LIUM | CC-BY-NC-ND | ✅ 真实演讲 | 较高 | 高(需 VAD 切句) | 商用受限,放弃 |
| 自抓 VOA / BBC Learning | 灰色 | ✅ | 易 | 高 | 版权风险,放弃 |

**决策**:V3.0 用 **Common Voice + LibriSpeech 子集**,各 ~2000 句覆盖 B1–C1。
版权干净、有官方 transcript、句子已对齐。

### DES-DICT-PLUGIN · plugin 与契约

```python
class DictationPlugin:
    skill = Skill.listening                    # 复用,不破坏 hub 五卡片结构

    def generate(self, req) -> list[GeneratedItem]:
        # 从 items 表按 source='dictation' + 难度区间 + concept_code 检索 N 条,
        # 不调 LLM、不调 TTS。payload 直接带 audio.url(指向 MinIO)。
        ...

    def grade(self, req) -> GradeResult:
        # 完全确定性:normalize + word-level diff → WER + ErrorDetail 列表。
        # LLM 不参与判分(可后续加"解释为什么错"作为 V3.1 增强)。
        ...
```

`payload` 形状(扩展现有 listening payload,前端无需新组件):
```jsonc
{
  "transcript": "...",              // 标准答案;作答前不下发
  "audio": { "url": "...", "voice": "human", "speed": 1.0, "duration_ms": 6800 },
  "stem": "请逐字听写下面的句子",
  "options": [],                    // 主观题(同写作),走 answer_text 路径
  "source": "common_voice",         // 用于统计/筛选
  "concept_code": "dictation.short_sentence"
}
```

### DES-DICT-GRADE · 评分算法(确定性)

1. **normalize**(双侧):lower + 去标点 + 数字写法归一(`5 → five`)+
   常见缩写展开(`it's → it is`,可配置)。
2. **token diff**:用 `difflib.SequenceMatcher` 跑词级 diff,得到
   `equal / replace / delete / insert` 操作序列。
3. **score**:`1 - WER`,clamp 到 [0,1]。
4. **ErrorDetail**(每个非 `equal` 词一条):
   - `replace`:`original=学生词, correction=参考词, error_type='听辨'`
   - `delete`:`original='(漏)', correction=漏掉的词, error_type='漏词'`
   - `insert`:`original=多写的词, correction='(去掉)', error_type='多词'`

错题本天然兼容:每个错词作为一条 `errors` 行,走 Leitner SRS。复习时
**同一句重听**(优先)或同 concept_code 的相似句。

### UPG-DATA-INGEST · 离线数据流水线

```
Common Voice .tar.gz / LibriSpeech .tar.gz
    │
    ▼  scripts/ingest_dictation.py  (一次性,本机或 GPU 机)
  - 筛长度 3–15 秒、文本 5–25 词
  - WhisperX/silero-vad 校验有声段(质检)
  - 难度评分:词数、句法 syntax_levels.level_for() 反查 → est_difficulty
  - 标准化 transcript(同 grade normalize)
  - 上传 mp3 → MinIO(同 bucket,prefix dictation/)
  - 写 items 表:source='dictation', payload={audio, transcript, ...}
```

灌库一次,以后纯检索。**runtime 不需要 corpus 文件**。

### DES-DICT-UI · 前端

**复用现有听力页**(`/practice/listening`),通过 payload 形状自动切换:

| 当前(generated) | 听写(dictation) |
|---|---|
| 音频 + 四选一 | 音频 + 文本输入框 |
| 单次播放即可 | **逐句循环、慢速、按词跳转** 必需 |
| 选项判断 | WER + 词级红绿 diff 反馈 |

UI 改动:
- `AudioPlayer` 加 **逐句重听/跳到上一句下一句**(item 内部句子用时间戳分段时)
- 复用 `WritingPlugin` 的 `<textarea>` 作答路径(已有);提交按钮文案 "提交听写"
- 新 `DictationFeedback` 组件:绿色等价词、红色错词 + 正确写法、灰色多写词

### 自适应

复用 `EloAbilityModel`:
- 选题:`select_difficulty(user_id, Skill.listening)` 落在 [diff_lo, diff_hi]
  的 items 中随机抽 N 条;
- 判分后:用 `score >= LISTENING_PASS`(默认 0.7)更新能力(与写作一致路径);
- 长难句梯度:`syntax_levels` 在 ingest 期写入 `concept_code`,选题可按档过滤。

## V3.0 里程碑(估时按"一人,可中断")

| M | 内容 | 验收 |
|---|---|---|
| **M1 数据** | 灌 500 条 Common Voice + 500 条 LibriSpeech 入库,可用 `GET /api/items?skill=listening&source=dictation` 列出 | items 表 ≥ 1000、MinIO 对应 mp3 可拉 |
| **M2 plugin** | `DictationPlugin` 完成,挂进 registry;判分单测 ≥ 12 个 case(纯/标点/缩写/数字/漏词/多词) | `/api/practice/start?skill=listening&mode=dictation` 走通 |
| **M3 UI** | 听力页按 payload 分支;diff 反馈组件;音频"逐句"控制 | 浏览器可完整完成一道听写,作答后看到词级 diff |
| **M4 自适应+复习** | Elo 联通;错词进 errors 表;`/review` 能复习听写错词 | 错题本里看得到 `error_type='听辨/漏词/多词'` 的条目 |

每个 M 独立 PR,可单独 merge。中途用户体验逐步增强,不阻塞已有听力。

## 风险与取舍

| 风险 | 应对 |
|---|---|
| Common Voice 整包很大(几十 GB) | 只下载 `cv-corpus-XX/en/clips` 子集,通过元数据 csv 抽样 |
| 标准化激进会"对的也判错" | 评分前默认 strict,提供 `normalize_level` 开关给用户选 |
| 听写 UI 比选择题重 | M3 先做核心(文本框 + 提交 + diff),逐句/跳转放 V3.1 |
| 与现有 ListeningPlugin 共存的 UX | hub 上不分拆;练习页根据 `payload.audio && !payload.options` 自动切 |
| 灌库脚本一次性,文档很重要 | M1 验收要求 `scripts/ingest_dictation.py` 有 README |

## 不在本期(明确排除)

- 流式 ASR 比对(说话时实时对照)→ V3.2
- TED / VOA 等版权敏感语料 → 永不(除非买授权)
- LLM 解释"为什么错"→ V3.1 增强(可选)
- 移动端音频缓存离线播放 → V4

## artifact 索引

| 类型 | ID | 路径 | 状态 |
|------|-----|------|------|
| 设计 | DES-DICT-PLUGIN / GRADE / UI | (本文内联) | proposed |
| 升级 | UPG-FEAT-DICT / DATA-INGEST | (本文内联) | proposed |

## 端到端追溯矩阵

| REQ | REC | UPG | DES |
|-----|-----|-----|-----|
| REQ-V3-001 真人音频听写 | REC-FEAT-DICT, REC-DATA-CORPUS | UPG-FEAT-DICT, UPG-DATA-INGEST | DES-DICT-PLUGIN, DES-DICT-UI |
| REQ-V3-002 词级反馈 | REC-FEAT-DICT-DIFF | UPG-FEAT-DICT-DIFF | DES-DICT-GRADE |

## 人工评审清单

- [ ] 数据源决策(Common Voice + LibriSpeech)是否接受;有无其他偏好语料
- [ ] 不创建新 Skill、复用 `listening` 是否符合预期 UX
- [ ] 判分用 WER + 词级 diff(不用 LLM)是否接受
- [ ] M1→M4 拆分是否合理;是否优先全做完 M1+M2 再上 UI
- [ ] V3.1 范围(LLM 解释 / 逐句跳转)是否纳入本期

---

[Phase 1/3] REV → **pending(等你确认/调整)**
[Phase 2/3] DES → 内联在本文
[Phase 3/3] IMPL → blocked-on-review
