# 导出与面捕

## 生成真实模型

- 用 Cubism Editor 导入补好的分层文件，建立 ArtMesh、裁切、层级、变形器、参数和物理，保存可编辑模型，生成贴图集，再导出 SDK 数据。保留模型、贴图、显示信息、物理、表情、动作及实际引用的资源。
- 如环境没有编辑器，可选择具备许可的写入器。一个可复测的独立实现是 [MIT 授权的写入工具](https://github.com/realwandering/live2d-autorig-claude/tree/9c21423559cd4dafebf4c4304f1b2dacdd9f7d31)。先审查来源和依赖。使用其 src/autorig/build.py 的 RigBuilder、ArtMeshSpec 与 src/moc3/io.py 的 Moc3。对自定义 atlas 单独设置 UV 和 texture_no，避免把重叠的可动图层预合成。把 canvas_width、canvas_height、origin_x、origin_y 校正为实际像素值，顶点使用以画布中心为原点的模型单位。多参数键形按第一维变化最快排列，实际用 XY 不对称位移复核。写入后必须独立加载。保留分层图、生成代码和第三方许可，明确没有 .cmo3 时的编辑边界。
- 检查每个文件名大小写和相对路径。运行目录内放一个主 model3.json，引用二进制 .moc3 和独立 PNG。physics3.json、cdi3.json、exp3.json 与 motion3.json 只声明已存在且可加载的项目。不要分发运行库、无授权样例、原始摄像头录像或系统路径。

## 参数约定

| 动作 | 参数 | 常用端点 |
| --- | --- | --- |
| 头部 | ParamAngleX / Y / Z | -30 到 30，中立为 0 |
| 视线 | ParamEyeBallX / Y | -1 到 1，中立为 0 |
| 左右眨眼 | ParamEyeLOpen / ParamEyeROpen | 闭 0，开 1 |
| 左右眉毛 | ParamBrowLY / RY、ParamBrowLAngle / RAngle | -1 到 1 |
| 说话 | ParamMouthOpenY、ParamMouthForm | 0 到 1、-1 到 1 |
| 呼吸 | ParamBreath | 0 到 1 |

## 复测与挂载

准备独立 Python 环境。静态脚本只用标准库，动态脚本使用 live2d-py==1.1.1 和 glfw，需可用的桌面 OpenGL。动态测试在隐藏窗口里对导入模型执行 Draw，比较中立与两端的实际顶点。颜色和透明度变化需额外做逐帧视觉检查。以下 map 样例需换成真实的 ArtMesh ID。

```json
{
  "ParamEyeBallY":{"move":["IrisLeft","IrisRight"],"fixed":["FaceSkin"],"axis":"y","sign":1},
  "ParamEyeLOpen":{"move":["LidLeft"],"fixed":["LidRight"]},
  "ParamMouthOpenY":{"move":["LipBottom"]}
}
```

向 VTube Studio 的模型目录复制完整子文件夹，加载后选择对应设备的 Auto-Setup，再校准正视、睁闭、左右和开口。遇到只能眨眼，先查输入值是否变化，再查目标参数、范围、覆盖动画及裁切层。物理输入与相机参数分开，输出目标避免被跟踪组件重复写入。保留用户已有的设备校准文件。

参考 [官方导出说明](https://docs.live2d.com/en/cubism-editor-manual/export-moc3-motion3-files/) 和 [VTube Studio 导入说明](https://github.com/DenchiSoft/VTubeStudio/wiki/Loading-your-own-Models)。
## 网格写入工具

把所列写入器的 src 和本技能的 scripts 加入 PYTHONPATH，安装 numpy、Pillow。在新路径可用以下命令生成单层移动测试，输入必须是九列布局。样例中的原图坐标从左上角起算。

```sh
python scripts/layer_mesh.py atlas.json Face sample.moc3 --width 2000 --height 3200 --ppu 1000
```

单层测试只检查坐标。制作角色时用 layer_mesh.canvas 建画布，用 rectangle 为不同部位生成初始网格，按轮廓调整顶点。用 builder.add_param 和 add_part 建参数和部件。给每个 ArtMeshSpec 提供独立 deform，按 cell 查询各绑定参数键值。输出顶点为二维数组，原图点 (x,y) 对应 ((x-width/2)/ppu,(height/2-y)/ppu)。在 export 中用 masks={虹膜索引:眼白索引} 指定每个虹膜对应的裁切层。用 opacity={部件网格索引:键形透明度列表} 控制口型过渡与脸红。另写运行清单和物理配置，再用独立运行库验证。现有输出文件不会被覆盖。