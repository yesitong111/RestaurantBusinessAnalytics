# Real Data Onboarding Plan (Local Only)

本计划用于**未来**在个人电脑上试运行真实门店 Excel，不是当前默认演示流程。

## Principles

1. Never commit real Excel / real SQLite to GitHub  
2. Never auto-import `data/source_copy/`  
3. Always：副本 → 预览 → 检查 → 确认  
4. Use **本地真实数据模式** (`RBA_DATA_MODE=local` / `run_local.bat`)  
5. Keep demo DB and local DB isolated under `data/processed/demo` vs `data/processed/local`

## Steps

1. **另存副本**：从共享表另存到本机私有目录（不要覆盖原共享表）  
2. **只读分析**：必要时先用研究脚本检查 Sheet/字段（不写回源文件）  
3. **字段映射确认**：对照 `docs/metrics_dictionary.md` 与导入页映射说明  
4. **业务口径确认**：登记收入 / 公司回款 / 支出分类边界  
5. **启动本地模式**：`run_local.bat`  
6. **手动导入**：上传副本 → 预览 → 质量检查 → 勾选确认 → 导入  
7. **核对**：看板合计 vs Excel 合计；异常列表人工确认  
8. **备份**：在「数据库备份」创建备份并下载到安全位置  
9. **作品集脱敏**：仅用 `data/demo` 或重新生成脱敏文件；勿用真实金额截图公开发布  

## What V1.2 does NOT promise

- Auto recognition of every future Excel layout  
- Multi-user concurrent editing  
- Meituan / 闪购 / 点桌码 API sync  
- True food cost / gross margin / 客单价 without supporting fields  
