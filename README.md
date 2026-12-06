# UF-LOCO — Thaad Edition

Custom firmware fork and web control panel for the **Ubiquiti UFiber Loco (UF-LOCO)** GPON ONT, turning a stock single-purpose ONT into a fully configurable GPON identity platform.

This is a **real firmware modification** — a rebuilt root filesystem repacked into a flashable `.img` — not a browser skin or a hidden page. It ships with a baked-in build tag so you always know exactly which build is on the device.

> **Scope:** personal R&D on hardware the author owns, on the author's own line. No ISP, subscriber credentials, or private keys are included in this repository.

---

## Screenshots

| Dashboard | Identity Engine |
|---|---|
| ![Dashboard](docs/dashboard.png) | ![Identity Engine](docs/identity-engine-top.png) |

| OMCI identity & live readout | Settings |
|---|---|
| ![Identity Engine — OMCI](docs/identity-engine-bottom.png) | ![Settings](docs/settings.png) |

| System | Raw / Tools |
|---|---|
| ![System](docs/system.png) | ![Raw / Tools](docs/raw-tools.png) |

> GPON serial redacted in these screenshots.

---

## Platform

| Item | Value |
|---|---|
| Device | Ubiquiti UFiber Loco (UF-LOCO) |
| SoC | Broadcom **BCM6848** (MIPS, big-endian) |
| OS | Broadcom CMS (legacy MDM data model) |
| Flash layout | Dual firmware image (A/B) |
| Default address | `192.168.1.1` |
| Base firmware | `UF-LOCO v4.2.0.1679-2c1` (obtained from Ubiquiti; **not redistributed here**) |

---

## What's in the fork

### 1. Custom web panel (`panel/`)
A complete replacement UI served by the on-device `httpd`:

- **Dashboard** — live device status, running image, Thaad build tag.
- **Identity Engine** — the core tool (see below).
- **Settings** — network mode, VLAN, services.
- **System** — firmware upload & flash, reboot, info.
- **Raw / Tools** — raw diagnostic dumps (`poll.cgi`, `getcfg.cgi`, `route.cgi`) for troubleshooting.

### 2. GPON Identity Engine
A single page that controls how the unit presents itself to the OLT:

| Group | Fields |
|---|---|
| GPON serial & vendor | GPON serial number, 4-char vendor ID, force-vendor-prefix toggle, OLT vendor profile |
| PLOAM auth | PLOAM password (ASCII or HEX) |
| LOID auth | LOID username / password |
| VLAN | WAN VLAN ID, VLAN translation |
| OMCI inventory identity | Equipment ID, Vendor ID, ONT hardware version, software version (image 0 / image 1) |

Writable config fields are persisted to the device config and applied on reboot. The OMCI inventory attributes have **no live register** on BCM6848 — they are written into the firmware image itself ("Save & bake identity" rebuilds a new `.img`).

### 3. Baked build indicator
Every build carries a `THAAD BUILD` tag shown on the Dashboard, the System tab, the Identity field, and the footer — so a flash can be positively confirmed, not guessed.

---

## Firmware image format (`.img`)

The Ubiquiti `.img` is a wrapper around a UBI volume:

| Field | Value |
|---|---|
| Magic | `UBNT` header |
| UBI region offset | `0x360040` |
| Trailer size | `0x54` (84 bytes) |
| Region size | `total − 0x54 − 0x360040` = `6684608` bytes |
| Total image size | `10223700` bytes (must be preserved) |
| Integrity | Broadcom CRC at `total − 20`, big-endian |

The CRC is computed as:

```python
crc = (zlib.crc32(data[:total-20]) & 0xffffffff) ^ 0xffffffff
```

See [`build/patch_thaad.py`](build/patch_thaad.py) for the exact repack + CRC logic.

---

## Build method (manual)

Prerequisites on the build host: `mksquashfs` (squashfs-tools), `ubinize` (mtd-utils), `python3`.

**1. Prepare the modified rootfs**
Unpack the stock image's UBI/squashfs, drop the Thaad `panel/` files into `webs/`, and keep the tree in `build/rootfs_thaad/`.

**2. Build the squashfs**
```sh
mksquashfs build/rootfs_thaad build/rfthaad3.sqfs \
    -comp xz -b 131072 -noappend -all-root
```

**3. Wrap it in a UBI volume**
```sh
ubinize -p 131072 -m 2048 -o build/ubithaad3.ubi build/ubinize.ini
```
`ubinize.ini` ([here](build/ubinize.ini)) declares a single autoresize volume so the rootfs grows into the full region on first boot.

**4. Inject into the base image and fix the CRC**
```sh
python3 build/patch_thaad.py \
    UF-ONU.UF-LOCO.v4.2.0.1679-2c1.200512.1457.img \
    build/ubithaad3.ubi \
    UF-LOCO-thaad-edition.v4.2.0.img
```

The script pads the UBI with `0xFF` to fill the region, asserts the total size is unchanged, and rewrites the big-endian Broadcom CRC. Output is a flashable `.img`.

---

## Flashing

The Thaad panel flashes over the stock protocol:

1. **System** tab → **Upload & Flash** → select the built `.img`.
2. The panel `POST`s the file to `upload.cgi`, validates it, then `POST`s `fwflash.cgi` to write and reboot (~60 s).
3. After reboot, confirm the `THAAD BUILD` tag on the Dashboard footer.

> ⚠️ **Never cut power during a flash.** A power loss mid-write can brick the device. Wait for the reboot to complete.

---

## GPON registration notes

OLT registration is gated by the **GPON serial number** (vendor prefix + serial) and, where enabled, the **PLOAM / LOID** password — *not* by the OMCI equipment-id or version strings, which are inventory/display fields only.

To present as a different ONT for registration:
- Set the GPON serial and vendor prefix to the target values (`HWTCxxxxxxxx` style).
- Select the matching OLT vendor profile.
- Set PLOAM / LOID to match the line's authentication mode (many networks use serial-only auth with no password).

The OMCI inventory identity (equipment ID, hardware/software version) is cosmetic for registration and is handled separately via the bake step.

---

## Repository layout

```
panel/        Thaad web UI (index.html, login.html, thaad-red.css)
build/        Repack tooling (patch_thaad.py, ubinize.ini)
README.md     This document
```

---

## Disclaimer

For education and interoperability research on hardware the author owns. The base firmware is the property of Ubiquiti Inc. and is **not** included or redistributed here — only original tooling and UI. Use on your own equipment and line, at your own risk.
