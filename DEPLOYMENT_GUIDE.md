# Streamlit Cloud 部署指南

## 📋 部署前准备

### 1. 确认文件完整性

确保以下文件已创建：

```
findash_pro/
├── pages/
│   ├── 1_数据获取.py
│   ├── 2_数据清洗.py
│   ├── 3_数据分析.py
│   ├── 4_数据可视化.py
│   ├── 5_模板预处理.py
│   └── 6_月度业绩表处理.py  ← 新增
├── utils/
│   ├── performance_data_validator.py      ← 新增
│   ├── performance_data_cleaner.py       ← 新增
│   ├── performance_data_processor.py      ← 新增
│   ├── performance_data_analyzer.py       ← 新增
│   ├── performance_data_visualizer.py     ← 新增
│   ├── performance_template_manager.py    ← 新增
│   ├── performance_file_manager.py       ← 新增
│   ├── performance_workflow_manager.py    ← 新增
│   ├── __init__.py
│   ├── data_loader.py
│   ├── data_processor.py
│   ├── exporter.py
│   ├── template_manager.py
│   └── visualization.py
├── config/
│   └── settings.py
├── .streamlit/
│   └── config.toml                    ← 新增
├── requirements.txt                     ← 新增
├── .gitignore                          ← 新增
├── app.py
└── README.md
```

### 2. 本地测试

在部署前，先在本地测试应用是否正常运行：

```bash
cd "d:\python data\pycharm data\py1\findash_pro"

# 安装依赖
pip install -r requirements.txt

# 运行应用
streamlit run
```

访问：`http://localhost:8501`

### 3. 修复潜在问题

#### 问题1：导入错误

如果出现 `ModuleNotFoundError`，检查 `utils/__init__.py` 是否正确导出所有模块。

#### 问题2：文件路径错误

确保所有文件路径使用正确的路径分隔符：
- Windows：`\`
- Linux/Mac：`/`

#### 问题3：权限问题

确保模板库目录有写权限。

---

## 🚀 Streamlit Cloud 部署步骤

### 步骤1：创建 GitHub 仓库

1. 访问 [GitHub](https://github.com) 并登录
2. 点击右上角的 `+` 按钮，选择 `New repository`
3. 仓库名称：`findash-pro`（或您喜欢的名称）
4. 设置为 `Public` 或 `Private`
5. 点击 `Create repository`

### 步骤2：初始化 Git 仓库

```bash
cd "d:\python data\pycharm data\py1\findash_pro"

# 初始化 Git
git init

# 添加所有文件
git add .

# 提交更改
git commit -m "Initial commit: 月度业绩表处理系统"
```

### 步骤3：关联远程仓库

```bash
# 添加远程仓库（替换为您的仓库地址）
git remote add origin https://github.com/您的用户名/findash-pro.git

# 推送到 GitHub
git branch -M main
git push -u origin main
```

### 步骤4：部署到 Streamlit Cloud

#### 方法A：通过 Streamlit Cloud 网站部署（推荐）

1. 访问 [Streamlit Cloud Share](https://share.streamlit.io)
2. 点击 `Deploy now` 按钮
3. 使用 GitHub 账号登录（会跳转到 GitHub 授权页面）
4. 授权 Streamlit 访问您的 GitHub 仓库
5. 选择要部署的仓库：`findash-pro`
6. 选择分支：`main`
7. 点击 `Deploy` 按钮
8. 等待部署完成（通常需要 1-3 分钟）

#### 方法B：通过 Streamlit CLI 部署

1. 安装 Streamlit CLI：
```bash
pip install streamlit
```

2. 登录 Streamlit：
```bash
streamlit login
```

3. 部署应用：
```bash
cd "d:\python data\pycharm data\py1\findash_pro"
streamlit deploy
```

---

## 🌐 访问应用

### Streamlit Cloud 访问地址

部署成功后，会显示访问地址：

```
https://您的应用名.streamlit.app
```

例如：
```
https://findash-pro.streamlit.app
```

### 自定义应用名

在部署前，可以自定义应用名称：

1. 在项目根目录创建 `.streamlit/config.toml`（已创建）
2. 添加以下配置：
```toml
[server]
port = 8501
headless = true
```

3. 部署时，Streamlit 会使用仓库名作为应用名

### 自定义域名（需要付费）

Streamlit Cloud 支持自定义域名，但需要付费计划：
1. 访问 [Streamlit Cloud Pricing](https://streamlit.io/cloud)
2. 选择合适的计划
3. 按照说明配置自定义域名

---

## 🔄 更新应用

### 修改代码后更新

```bash
# 查看修改的文件
git status

# 添加修改的文件
git add .

# 提交更改
git commit -m "Update: 修复了某个问题"

# 推送到 GitHub
git push
```

Streamlit Cloud 会自动检测到推送并重新部署应用。

### 强制重新部署

如果自动部署失败，可以在 Streamlit Cloud 网站手动触发重新部署：
1. 访问 [Streamlit Cloud Dashboard](https://share.streamlit.io)
2. 找到您的应用
3. 点击 `⋮` 菜单
4. 选择 `Redeploy`

---

## 📊 应用功能说明

### 月度业绩表处理页面

访问应用后，会看到以下页面：

1. **数据获取**：上传主表和辅助表
2. **数据清洗**：清洗数据
3. **数据分析**：生成透视表和分析
4. **数据可视化**：查看图表
5. **模板预处理**：创建和管理模板
6. **月度业绩表处理**：**核心功能**
   - 模板构建：以上月业绩表为基准，固化全流程为标准化模板
   - 模板复用：本月业绩表直接复用模板，一键完成全流程处理

### 使用流程

#### 创建模板流程

1. 访问「月度业绩表处理」页面
2. 切换到「模板构建」标签页
3. 上传上月业绩表文件
4. 配置处理规则（筛选条件、上月数据路径等）
5. 点击「开始构建模板」按钮
6. 等待处理完成
7. 查看构建结果和生成的文件

#### 应用模板流程

1. 访问「月度业绩表处理」页面
2. 切换到「模板复用」标签页
3. 从下拉列表选择模板
4. 上传本月业绩表文件
5. 配置新数据的年份和月份
6. 点击「一键应用模板」按钮
7. 等待处理完成
8. 查看应用结果和生成的文件

---

## ⚠️ 常见问题

### Q1: 部署失败，提示 "Module not found"

**原因**：依赖包未正确安装

**解决方法**：
```bash
# 在本地测试
pip install -r requirements.txt

# 确保所有依赖都在 requirements.txt 中
```

### Q2: 应用运行缓慢

**原因**：数据量大或网络问题

**解决方法**：
1. 优化数据量（分批处理）
2. 使用缓存
3. 检查网络连接

### Q3: 文件上传失败

**原因**：文件太大或格式不支持

**解决方法**：
1. 检查文件大小（Streamlit Cloud 限制 200MB）
2. 确保文件格式正确（.xlsx 或 .xls）
3. 压缩大文件

### Q4: 模板无法加载

**原因**：模板文件损坏或路径错误

**解决方法**：
1. 检查模板文件是否存在
2. 验证模板 JSON 格式
3. 重新创建模板

### Q5: 图表无法显示

**原因**：数据为空或配置错误

**解决方法**：
1. 检查数据是否为空
2. 验证图表配置
3. 查看浏览器控制台错误信息

---

## 🔒 安全建议

### 1. 数据安全

- 不要在代码中硬编码敏感信息（如密码、API密钥）
- 使用环境变量存储敏感配置
- 定期备份重要数据

### 2. 访问控制

Streamlit Cloud 默认公开访问，如需限制访问：
- 考虑使用自建服务器方案
- 添加用户认证机制

### 3. 数据隐私

- 不要在公开仓库中提交真实数据
- 使用测试数据
- 定期清理临时文件

---

## 📈 性能优化

### 1. 减少启动时间

- 使用 `@st.cache_data` 缓存数据
- 延迟加载大型数据集
- 优化导入语句

### 2. 减少内存使用

- 及时清理不再使用的数据
- 使用数据类型优化
- 限制同时处理的数据量

### 3. 提升用户体验

- 添加加载进度条
- 显示处理状态
- 提供友好的错误提示

---

## 📝 维护指南

### 日常维护

1. **监控应用状态**
   - 定期访问应用，确保正常运行
   - 检查 Streamlit Cloud Dashboard

2. **更新依赖**
   - 定期更新依赖包
   - 修复安全漏洞

3. **备份数据**
   - 定期备份模板库
   - 备份重要配置文件

### 故障处理

1. **查看日志**
   - Streamlit Cloud 提供日志查看功能
   - 本地测试时查看终端输出

2. **回滚版本**
   - 使用 Git 回滚到稳定版本
   - 保留最近几个版本

3. **联系支持**
   - 查看文档和 FAQ
   - 搜索已知问题

---

## 🎯 总结

### 部署检查清单

- [ ] 所有文件已创建
- [ ] 本地测试通过
- [ ] GitHub 仓库已创建
- [ ] 代码已推送到 GitHub
- [ ] Streamlit Cloud 部署成功
- [ ] 应用可以正常访问
- [ ] 核心功能测试通过

### 下一步

部署成功后，您可以：

1. **分享应用**：将应用链接分享给团队成员
2. **收集反馈**：收集用户使用反馈
3. **持续改进**：根据反馈优化功能
4. **扩展功能**：添加更多业务场景支持

---

## 📞 技术支持

### 官方文档

- [Streamlit 官方文档](https://docs.streamlit.io)
- [Streamlit Cloud 文档](https://docs.streamlit.io/streamlit-cloud)
- [GitHub 文档](https://docs.github.com)

### 社区支持

- [Streamlit 社区论坛](https://discuss.streamlit.io)
- [Stack Overflow](https://stackoverflow.com/questions/tagged/streamlit)

### 联系方式

如有问题，请：
1. 查看本文档的常见问题部分
2. 搜索官方文档和社区论坛
3. 提交 Issue 到 GitHub 仓库

---

**祝您部署顺利！** 🎉
