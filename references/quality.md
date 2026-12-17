# 全风格强制验收

以下命令从 Skill 根目录执行。用作品目录替换 DIR。每个独立版本使用自己的目录。脚本失败、工具缺失、未实际查看或证据不全时停在对应阶段，说明具体缺项。禁止用模拟记录、空数组或预填零值代替检测。用户原话由执行者核对，脚本不能证明用户意图。

## 风格确定后

1. 运行 python3 scripts/workflow_gate.py record-style --output DIR --style "所选风格" --evidence "用户原话"，随后运行同脚本 check --output DIR --next choice。询问用户是否先看四张静态画面，未答等候。下列命令均从 Skill 根目录运行，替换 DIR 和用户原话。只执行所选分支。
   - A 先看：python3 scripts/workflow_gate.py choose-keyframes --output DIR --mode review --evidence "用户原话"。检查 check --output DIR --next keyframes 后执行第 2–4 步。
   - B 跳过：python3 scripts/workflow_gate.py choose-keyframes --output DIR --mode skip --evidence "用户原话"。直接检查 check --output DIR --next sample，跳过静态交付和审批，仍执行第 2 步的工程规范与所有动态验收。
   - 改选时重新记录，旧审批失效。已有旧版四图批准记录的项目按选看续做。
2. 先做可复用的静态场景和组件。横屏统一 1920×1080 设计坐标，其他画幅等比重排。子部件继承父变换，连接端点、标注锚点和遮挡区从同一帧实际变换后的位置计算。先算对象、再算相机和投影、最后画线和字幕。以绝对帧号和固定种子复现，随机跳帧与顺播对照，分段沿用全局帧号。
3. 用正式代码渲染四张不同的 PNG 到 keyframes/01.png 至 04.png。依次检验整体空间、近景结构与材质、核心动作中间态、最拥挤的转场或最长字幕。短片也取四种构图状态。口播使用真实素材合成。优先目标分辨率，短边至少 720。按原尺寸和手机缩略图对照风格原例，检查轮廓、局部细节、明暗层次、字体基线、主体与背景分离。扁平风格以路径、间距和层次体现精度。记录每张图的场景、时间、检查结论。不得以图库封面代替。
4. 同时交付离线 keyframes/index.html，复用正式组件，支持按钮和左右键切换、单张原图查看，注明镜号、时间、字幕与视觉重点。不要依赖本机绝对路径。验证字体加载、切换和图文对应。向用户逐张展示并等待整组明确认可。执行 confirm-keyframes --output DIR --evidence "用户原话"，再 check --output DIR --next sample。下文省略 python3 scripts/workflow_gate.py 前缀。主题、风格或关键帧改变时重新记录对应确认，下游批准失效。旧工程缺记录时补齐，不继承旧样片批准。

## 样片和全片各做一次

作品放在 DIR/sample 或 DIR/final，包含全部本地依赖。证据放在对应 DIR/qa/sample 或 DIR/qa/final，避免写入被校验目录。

- 按实际帧率逐帧渲染，帧号从 0 到 ceil(秒数×fps)−1。用 scripts/capture_qa.js 的 captureQA(canvas,fps,seconds,render,emit) 或等效采集器。render(i) 完成实际绘制并返回本帧测量结果，emit(row,canvas) 将每行 JSON 写入 frames.jsonl 并保存抽帧图。DOM、视频及字幕必须计入最终合成，单层画布不完整时采集整个画面。不要用实时录屏推测逐帧结果。
- 逐帧从渲染器取得可见对象实际轮廓、字号、变换和端口。检查文字实测边界相对安全区的溢出 overflow、非设计重叠 overlap、字幕遮挡重点 occlusion、非预期线段相交 crossings、字体失败或意外回退 fonts、跳帧或接缝突变 jumps、非设计闪帧 flash。七项均为整数计数，必须全部为 0。对故意遮挡、跨层相交、设计闪光按对象和帧段记录依据。无相关对象时注明原因。端口 ports 为每个连接的 [实际端点x,y,目标端口x,y] 数组，统一换算到输出像素，欧氏误差 ≤1px。没有连接时用 []。
- 采集器自动添加 frame 和相邻帧归一化平均像素差 delta。检查所有局部尖峰及前后帧，另查单帧亮暗反转、停帧、丢帧和每个拼接点。每 0.5 秒向下取整抽帧，另查首尾。逐张查看并记录，复杂转场、快速运动和接缝区逐帧加密，实际连续播放全段。60 秒 30fps 应检查 1800 帧，至少 120 个等间隔样张及末帧。
- 实测节拍和动作落点，偏差 ≤2 帧。实际试听并测试播放、暂停、拖动、重播、静音和音画同步。无音轨或无卡点写明原因。要求导出 MP4 时将文件置于 final 内，按解码后成片复查全时间轴、帧数、时长、声音与接缝，将结论记入报告。每种交付版本单独验收。

## 记录与放行

在采集后运行 python3 scripts/quality_gate.py DIR sample 或 final，取得 build、trace 两个摘要。将它们与以下实测字段写入对应 qa 目录的 review.json。

- fps、seconds 取实际时间轴。reviewed 为亲自查看的帧号数组。visual、motion、seams、player、audio 分别填写具体观察、证据相对路径及不适用原因。beats 为 [目标帧,实测帧] 对的数组。spikes 为以帧号字符串作键的逐项复查说明。unresolved 是未解决问题数组。
- 先用空 spikes 对象运行检查，按报出的帧号检查并记录设计意图。真实缺陷要修源码，重新采集、复看并复检。禁止仅刷新摘要。脚本验证记录覆盖、数值和文件一致性，感知质量及语义由实际审看负责。
- 样片展示前 check --output DIR --next preview。用户明确认可整段后 confirm-sample --output DIR --evidence "用户原话"，再 check --output DIR --next full。交付前 check --output DIR --next deliver。向用户提供作品、验收记录和实际限制。只做样片时停在样片阶段。
