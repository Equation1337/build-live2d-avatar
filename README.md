# Live2D 角色制作与面捕

面向分层原画、三渲二角色和 VTube Studio 的中文制作 Skill。入口为 [SKILL.md](SKILL.md)。可与 [VRChat 角色制作](https://github.com/Equation1337/build-vrchat-avatar) 配合使用。

## 使用

下载仓库并解压，将含 SKILL.md 的文件夹命名为 build-live2d-avatar。在支持本地技能的客户端加载该目录，或让编程助手直接按 SKILL.md 工作。只使用已有授权的角色和素材。

示例请求

> 保留已确认的脸型与毛色，把已绑定角色做成可面捕的全身模型。分别测试双眼注视、眨眼、口型、发梢和耳尾惯性，给出运行包及回读结果。

## 工具

- [肩肘腕修形](references/arm-motion.md) 说明三段网格、局部跟随和回归采样。使用 [check_arm_reports.py](scripts/check_arm_reports.py) 复核已有的同规格关节报告和运行日志。
- [直播布局与防遮挡](references/streaming.md) 说明如何在 OBS 预留模型活动范围，检查主屏幕、待机、弹幕、礼物与曲名。

- [分层与网格](references/layers.md) 说明透明层、遮挡、正交镜头和裁剪坐标。
- [生成网格与写入](scripts/layer_mesh.py) 提供画布、矩形网格、双眼裁切、关键帧透明度与写入回读。需要自行准备有授权的分层素材和针对角色的形变函数。命令行示例仅生成测试平面。
- [静态检查](scripts/check_package.py) 核对运行目录、贴图尺寸、引用路径、物理链和图集重叠。
- [动态检查](scripts/test_motion.py) 调用独立运行库，比对驱动前后顶点和复位误差。
- [依赖与调用方法](references/runtime.md) 列出测试环境、外部写入器和面捕映射约定。建议在 Python 3.11 或更高版本的独立环境运行。

仓库仅包含通用流程和辅助工具。用户角色工程、摄像头数据、Cubism SDK、第三方写入器和编辑器均未随附。第三方工具的许可与部署条件由其提供方规定。运行数据和 Cubism 编辑器源工程用途不同，交付前要分别确认。
