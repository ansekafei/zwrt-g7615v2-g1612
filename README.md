# ZWRT 自建编译仓 — ZTE ZXHN G7615V2 联通版

基于 **fxfall/ZWRT 官方 `master`** 的 G7615V2 自定义构建，专为**联通 G7615V2（vid=77）**准备。

## 这个仓库做了什么

- 直接用 fxfall/ZWRT 官方 `master`，**不叠加第三方内核/功能补丁**；
  面板 LED 灯位已由上游 #841 实装（power=gpio1.6 / wlan=gpio1.13 / wps=gpio0.6），
  本仓库不再保留本地 LED 补丁或 `zte-wlan-led` 服务。
- 提供一份定制 `.config`（`configs/g7615v2.config`），在官方默认套件基础上加上：
  UPnP、zte-audit / zte-miniolt 与 Argon 主题（仅安装，不改默认主题）。本仓库已裁掉 PassWall/iStore/WOL/DDNS/DiskMan。
- 提供两条独立的编译工作流，并默认**自动追上游 `master` 最新提交**（想锁定复现再手动填 SHA）。

## 两条编译工作流

| 工作流 | 用途 | 产物 |
|---|---|---|
| **Build ZWRT Firmware** | 全量正式固件 | `*-squashfs-sysupgrade-r0-<hash>.bin` + 大 `*-initramfs.itb` |
| **Build Minimal Initramfs** | 精简 initramfs（去掉大包防 OOM） | 仅 `<20M` 的 `*-initramfs.itb` |

> **为什么有精简 initramfs**：G7615V2 只有 512M 内存，全量版把 PassWall
> (Xray/Sing-box/Hysteria) + iStore 等编进 initramfs 后解压 >180M，`cp -pr /* /new_root`
> 会触发 OOM。精简版只保留光猫本体（PON/FTTR/Wi-Fi/NPU）+ 诊断工具，用于 TTL 首刷 / 救砖 / 诊断。

## 怎么编译

1. **Fork 或克隆本仓库** 到你的 GitHub 账号。
2. 进 **Actions**，选对应工作流 → **Run workflow**：
   - `zwrt_ref`：**留空** = 自动追 fxfall/ZWRT `master` 最新 HEAD（推荐日常用）；
     想锁定复现时填提交 SHA（40 位完整或短 SHA 均可，短 SHA 会自动展开）。
   - `config_file`：默认 `configs/g7615v2.config`。
3. 等待编译（首次 45~90 分钟，ccache 命中后快很多），去 **Releases** 下载产物。
   - 已配置每天**北京时间 22:00**（UTC 14:00）自动触发一次全量构建；不需要可删工作流里的 `schedule`。

产物命名：
- `zwrt-zte-zx279133-zte_g7615v2-squashfs-sysupgrade-r0-<hash>.bin`（正式固件，写闪存；`<hash>` 为构建提交短 SHA，如 `-r0-357a899`，与固件版本号一致，LuCI 固件更新页按此识别）
- `zwrt-zte-zx279133-zte_g7615v2-initramfs.itb`（内存引导 / 首刷 / 救砖）

## 刷机（免拆机 / 免 TTL：原厂临时 Telnet + 空闲内核槽 + env 引导）

> **先看原版教程（推荐）**：[ssyyy863/ZWRT-G7615V2-NoTTL](https://github.com/ssyyy863/ZWRT-G7615V2-NoTTL)
> 那里有完整的实测实录、备份脚本、env 生成脚本和写入脚本，原理和命令以原仓库为准。
> 下面只是我们在联通 G7615V2-G-C 上的适配摘要，第一次刷请先读原仓库再动手。

本机**联通 G7615V2（HW V2.0，vid=77，256 MiB SPI-NAND）**实测流程，**不拆机、不需要 USB-TTL**。
本流程基于 [NoTTL 原仓库](https://github.com/ssyyy863/ZWRT-G7615V2-NoTTL)；
不同硬件/原厂分区基线的机器不要直接套用本流程的 env。

> 槽位随当前启动区不同：本机当时从 `rootfs1` 启动，空闲的是 `kernel2`，所以写 `/dev/mtd8 @ 0x4700000`；
> 如果你的机器从 `rootfs2` 启动，则写空闲的 `kernel1`（`/dev/mtd7 @ 0x1700000`）。写之前先 `cat /proc/cmdline` 确认。

### 准备工作

- 原厂**超级管理员**账号/密码；一台同网段、可提供 HTTP 的文件机（下文以 `192.168.1.2` 为例）。
- `zteOnu`（打开原厂临时 Telnet）、`mtd_flash_aarch64`、精简 `*-initramfs.itb`、正式 `*-squashfs-sysupgrade.bin`。
- 建议先拔光纤（避免 OLT 注册干扰）；刷机全程**不断电、不拔网线**。

### 步骤

1. **先完整备份原厂 flash**：整片 `mtd0` + 各物理分区 + `env.orig.bin`，`sha256sum -c` 全部通过再往下做。
   > 备份里含宽带账号/LOID/MAC/SN 等隐私，只留本地多份冷备，**不要上传到仓库或公开网盘**。
2. **打开原厂临时 Telnet**（只读准备，不改配置；必须使用原厂**超级管理员**账号密码，普通 Web 管理员会失败）：
   `./zteOnu -i 192.168.1.1 --port 80 -u '<原厂超级管理员账号>' -p '<原厂超级管理员密码>'`
3. **写空闲内核槽 + U-Boot env**（这一步会写 flash）：
   - 把 `initramfs.itb` 写入空闲槽：原仓库测试机从 `rootfs2` 启动，写 `/dev/mtd7`（`kernel1` @ `0x1700000`）；**我们这台从 `rootfs1` 启动，写 `/dev/mtd8`（`kernel2` @ `0x4700000`）**，env 的 `bootcmd` 读地址也相应改成 `0x4700000`、长度 `0x1800000`。
   - 可直接用原仓库 `scripts/write_initramfs_and_env.py` 改参数，**不要直接用原仓库现成的 env 二进制**（槽位和原厂版本都不一样）。
   - 用**自己的** `env.orig.bin` 生成新 env，只改 `bootcmd` 等必要项，保留原厂 `mtdparts`/`bootargs`，`bootcmd` 从空闲槽裸读 initramfs 并保留 `zxboot` 兜底；
   - 写入 `/dev/mtd1 @ 0x280000` 的 128 KiB env 块，回读校验后 `sync; reboot`。
   > 不要用别人的现成 env 二进制；不同原厂版本的 env 基线不同。
4. **进入内存版并正式刷入**：等待重启后 `ssh root@192.168.1.1`（内存版 root 无密码），确认 `cat /proc/mtd` 为 9 分区（`mtd6=kernel 16M`、`mtd7=ubi 216M`）：
   ```sh
   sysupgrade -T /tmp/sysupgrade.bin          # 先做镜像校验
   ubidetach -m 7 2>/dev/null || true
   ubiformat /dev/mtd7 -y
   sysupgrade -n /tmp/sysupgrade.bin
   ```
   写完全自动重启；SSH 断开属正常。
5. **验收**：等 30~90 秒后重新 `ssh root@192.168.1.1`，第一件事 `passwd` 设密码；确认 `/etc/openwrt_release`、`/proc/mtd`（9 分区）、LED、网络正常，并跑一次 `zwrt-ppu-selftest --quick`（期望 PASS 9 / FAIL 0）。
6. **后续升级**：直接在 LuCI「系统 → 备份与升级」上传 `*-squashfs-sysupgrade-r0-<hash>.bin` 即可，不再需要免 TTL 流程。

### 留后路（建议）

- 原厂整片备份至少留两份（本地 + 移动硬盘），刷机前确认 `env.orig.bin` 与整片 `0x280000` 处一致。
- 本机实测的 env 采用三级兜底：**启动 WRT 内核 → 失败则 `tftpboot rescue.itb` 进内存救援（TFTP 文件机需在线，光猫 LAN4 千兆口接文件机的 U-Boot eth0）→ 再失败才 `zxboot` 回原厂**。日常刷机不必用救援通道，但文件机要备好。
- 若 U-Boot 代码区或 env 本体被写坏，仍只能靠 TTL 或 SPI-NAND 编程器；没有备份和后路时不要动手。

## G1612 从光猫使用说明

- **光纤 FTTR**：主猫下行光口（蓝口）经分光器 → G1612 的 PON 口，两端复位后自动配对。
  注意光强：直连约 -6 dBm 会过载，建议每跳加 13~15 dB 衰减（1:8 分光器或 10 dB 衰减器）。
- **网线回传 / 原厂从猫纳管**：G1612(-C) 保持原厂从模式固件（不刷 ZWRT），主猫侧由
  **zmesh（ZMesh 主控中心）** 通过 `zte_oem` 模块的 **RoomPON（TCP 23003/23002）** 通道纳管。
  本仓库已默认编入 `luci-app-zmesh` / `zmeshd` / `zmesh-ctl`（中兴平台自动带 RoomPON 模块，
  PR #612 已修 G1612-C 注册格式，已合入 `master`（需 ≥ `598273c8d3`））。刷机后需手动启用 RoomPON：
  `uci set zmesh.roompon=roompon && uci set zmesh.roompon.enabled=1 && uci commit zmesh`，
  然后 `/etc/init.d/zmeshd enable && /etc/init.d/zmeshd reload`，G1612-C 重新上电登记。
- 注：旧栈 `zte-meshd` 已随 ZWRT 演进为 zmesh 新栈；G1612(-C) 原厂从猫走 RoomPON 注册，
  不依赖 EasyMesh（prplmesh）的 WSC 握手（prplmesh 只负责标准 OpenWrt EasyMesh 设备）。

## 常见问题

- 编译失败：进 Actions 看 `Build firmware` 末尾日志；上游 master 迭代快，重新 Run 一次（追最新）通常可解。
- `#496 not found` 报错：说明你填的 `zwrt_ref` 早于 PR #496 合入（`5ca28be9ca`），清空 `zwrt_ref` 追最新即可。
- `couldn't find remote ref` 报错：`git fetch` 不接受缩写 SHA；留空或用完整 SHA（工作流已能自动展开短 SHA）。
- 联通 PON 注册：XGPON 走 OMCI 直接发 `G7615V2` 型号；EPON 局端若校验短型号才需 `pon.main.onu_model='6152'`。
