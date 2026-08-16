#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
三年级冒险岛 · Hostinger 上传脚本
读取 deploy/hostinger_config.json 的凭据，把 deploy/hostinger-public_html/ 的【全部内容】
递归上传到远端 remote_dir（如 public_html）。支持 FTP（ftplib，默认）。
若配置 "protocol": "sftp" 且已安装 paramiko，则走 SFTP。

用法：
    python deploy/upload_hostinger.py

上传后会自动跳过不存在的字段校验；任何失败文件都会列出，不影响其他文件。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "hostinger_config.json")
LOCAL = os.path.join(HERE, "hostinger-public_html")


def load_cfg():
    if not os.path.exists(CFG):
        print("未找到配置文件：", CFG)
        print("请填写 host/user/pass/remote_dir 后再执行。")
        sys.exit(1)
    with open(CFG, encoding="utf-8") as f:
        c = json.load(f)
    # host/user/pass 必填；remote_dir 允许为空（空 = 使用 FTP 登录目录作为站点根）。
    for k in ("host", "user", "pass"):
        if k not in c or not str(c.get(k, "")).strip():
            print(f"配置缺少或为空：{k}，请先在 hostinger_config.json 填写。")
            sys.exit(1)
    if "remote_dir" not in c or not str(c.get("remote_dir", "")).strip():
        c["remote_dir"] = ""
    proto = (c.get("protocol") or "ftp").lower()
    c["port"] = int(c.get("port") or (21 if proto == "ftp" else 22))
    # 去掉 host 里可能误带的协议前缀（ftp://、sftp://、http:// 等），
    # 否则 ftplib/paramiko 的 connect 会把 "ftp://1.2.3.4" 当成主机名导致 getaddrinfo 失败。
    import re
    c["host"] = re.sub(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", "", str(c.get("host", "")).strip())
    return c


def upload_ftp(cfg):
    from ftplib import FTP

    print(f"[FTP] 连接 {cfg['host']}:{cfg['port']} ...")
    ftp = FTP()
    ftp.connect(cfg["host"], cfg["port"], timeout=30)
    ftp.login(cfg["user"], cfg["pass"])
    ftp.set_pasv(True)
    print("[FTP] 登录成功。")

    root = cfg["remote_dir"].strip("/")
    if root:
        try:
            ftp.cwd(root)
        except Exception:
            try:
                ftp.mkd(root)
                ftp.cwd(root)
            except Exception as e:
                print("无法进入/创建远端根目录", root, "->", e)
                sys.exit(1)
    else:
        # remote_dir 为空：FTP 登录目录即为站点根（如 Hostinger 默认进 /public_html），
        # 直接在当前目录上传，避免再次 cd/mkd 造成路径嵌套。
        print("[FTP] remote_dir 为空，上传到登录目录（当前目录）。")

    ok = err = 0

    def walk(local_dir, remote_dir):
        nonlocal ok, err
        for name in sorted(os.listdir(local_dir)):
            lp = os.path.join(local_dir, name)
            rp = f"{remote_dir}/{name}" if remote_dir else name
            if os.path.isdir(lp):
                # 仅创建远端目录（父目录已存在时忽略错误），不再 cwd，
                # 避免 STOR 用全路径时与 cwd 嵌套导致 550。
                try:
                    ftp.mkd(rp)
                except Exception:
                    pass
                walk(lp, rp)
            else:
                size = os.path.getsize(lp)
                with open(lp, "rb") as fh:
                    try:
                        ftp.storbinary(f"STOR {rp}", fh)
                        ok += 1
                        if ok % 8 == 0 or size > 500_000:
                            print(f"  已传 {rp} ({size // 1024} KB)")
                    except Exception as e:
                        err += 1
                        print(f"  ✗ {rp}: {e}")

    walk(LOCAL, root)
    try:
        ftp.quit()
    except Exception:
        pass
    print(f"[FTP] 完成：成功 {ok} 个文件，失败 {err} 个。")


def upload_sftp(cfg):
    try:
        import paramiko
    except Exception:
        print("未安装 paramiko，无法使用 SFTP。请 pip install paramiko，或把 protocol 改为 ftp。")
        sys.exit(1)
    print(f"[SFTP] 连接 {cfg['host']}:{cfg['port']} ...")
    t = paramiko.Transport((cfg["host"], cfg["port"]))
    t.connect(username=cfg["user"], password=cfg["pass"])
    sftp = paramiko.SFTPClient.from_transport(t)
    root = cfg["remote_dir"].strip("/")
    try:
        sftp.stat(root)
    except Exception:
        sftp.mkdir(root)
    ok = err = 0

    def walk(local_dir, remote_dir):
        nonlocal ok, err
        for name in sorted(os.listdir(local_dir)):
            lp = os.path.join(local_dir, name)
            rp = f"{remote_dir}/{name}"
            if os.path.isdir(lp):
                try:
                    sftp.stat(rp)
                except Exception:
                    sftp.mkdir(rp)
                walk(lp, rp)
            else:
                try:
                    sftp.put(lp, rp)
                    ok += 1
                except Exception as e:
                    err += 1
                    print(f"  ✗ {rp}: {e}")

    walk(LOCAL, root)
    sftp.close()
    t.close()
    print(f"[SFTP] 完成：成功 {ok} 个文件，失败 {err} 个。")


def main():
    cfg = load_cfg()
    print("本地目录：", LOCAL)
    print("远端目录：", cfg["remote_dir"], "协议：", cfg.get("protocol", "ftp"))
    proto = (cfg.get("protocol") or "ftp").lower()
    if proto == "ftp":
        upload_ftp(cfg)
    elif proto == "sftp":
        upload_sftp(cfg)
    else:
        print("未知 protocol：", proto)
        sys.exit(1)


if __name__ == "__main__":
    main()
