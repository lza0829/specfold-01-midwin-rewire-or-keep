# 谱折（specfold）

时域样条频域折演观测底座。端口：观测页 `8600`，控制面 `13600`。

```bash
docker compose down -v
docker compose up -d --build
```

打开 http://127.0.0.1:8600

## 半程改窗

线控可在缓冲装到一半时把窗权清册由矩形窗切到汉窗。切换后的对外口径只有两种，
互为对面、且对同一份夹具的过关判定完全互斥：

- `rewire`（整段重乘）：整条缓冲按新窗权从头整段重乘，抹去前半段的旧窗权乘积。
- `keep`（前半保留）：前 `mid_at` 个样点保留旧窗权乘积，其后新装入的样点乘新窗权。

口径由 `data/fixtures/midwin_policy.txt` 锁定（缺省 `keep`），运行期可用
`SPECFOLD_MIDWIN_POLICY` 临时覆盖（不落盘），冷启动后仍回到锁定值。常规样条（开场
固定窗权、中途不改窗）不受影响。

同场复现四档场景（四分之一处、二分之一处、紧贴动作前后、固定窗权对照）与内存安检：

```bash
python3 scripts/run_midwin.py
python3 scripts/probe_jia.py    # 甲套：窗权复现
python3 scripts/probe_yi.py     # 乙套：旁瓣复现
```

翻转口径后，四分之一处与二分之一处的过关状态成对互换；窗权清册、频箱对读旁瓣、
相位册页与终卷合读四页结论随之整体一致，左右两栏登记窗名由两条并发探针分别核验。
