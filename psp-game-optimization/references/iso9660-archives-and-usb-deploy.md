# ISO9660 Archives & Hardware-Verified USB Deployment

Structural invariants for rebuilding lossless PSP `.ISO` images, packing sub-archives for fast microSD streaming, patching pre-allocated LBA slots in-place, and copying contiguously over USB with unbuffered read-back verification.

---

## 1. PSP UMD / ISO9660 Structural Invariants

Always validate these rules in an independent read-only verifier (`0 FAILED`) before deploying:

- **System area:** Sectors `0..13` all `0x00`; sectors `14..15` all `0x20`.
- **Sector 16 (`PVD`):**
  - `vol_space_size * 2048 == os.path.getsize(iso_path)` and `vol_space_size % 16 == 0`.
  - `File Structure Version` (`@881`) == `2`.
  - Retain retail markers verbatim (`PVD+883` game ID/hash signature, `PVD+1024 = "CD-XA001"`).
- **Sector 17 (`VDT`):** `0xFF "CD001" 0x01` + zero padding.
- **Path Tables (`L`, `Opt-L`, `M`, `Opt-M`):** Distinct LBAs, `Opt` copies byte-identical to primary, strictly sorted `(depth, parent_idx, ASCII name)`, matching walked directory tree 1-to-1.
- **Directory records:**
  - `0` records crossing a `2048 B` sector boundary; trailing sector pad is `0x00`.
  - Valid both-endian `uint32`/`uint16` fields, `.` and `..` entries, strictly ASCII-sorted entries, **no `;1` version suffixes**.
  - Valid 14-byte `CD-ROM XA` system-use tags (`8d55 5841` for directories, `0d55 5841` for files).
- **PSP loader constraints:**
  - Total files under `/PSP_GAME/` `<= 450` (hard cap in `IsoLbnCache`).
  - Keep `/UMD_DATA.BIN` at its original LBA (commonly LBA `49`, exact retail bytes).
  - `/PSP_GAME/SYSDIR/UPDATE/*` may be removed; replace `BOOT.BIN` and optical padding (`SMALLPAD.DAT`) with `0`-byte stubs rather than deleting entries if the engine expects them in directory trees.
- **Alignment:**
  - Every non-empty file (except fixed `UMD_DATA.BIN`) aligned to **16 sectors (`32 KiB`)**.
  - Every streaming `.IMG` archive aligned to **32 sectors (`64 KiB`)** to match FAT32 `64 KiB` clusters.
- **Extent deduplication:** Two files may share the same LBA extent **only** if their original contents are byte-identical (`SHA-256`).
- **4 KiB file-size alignment:** Ensure total ISO size `% 4096 == 0` so Win32 `FILE_FLAG_NO_BUFFERING` unbuffered reads succeed cleanly.

---

## 2. Sub-Archive Rebuilding & Lossless Recompression

1. **Uncompressed `.ISO` only for streaming games:** `.CSO`/`.ZSO` forces Allegrex CPU decompression on every random read during open-world traversal. Save space losslessly inside the `.ISO` instead (padding removal + file/chunk dedup + optimal Deflate on already-compressed archives).
2. **Hot-Pool deduplication + spatial ordering:**
   - Hash repeated chunks (`SHA-256`) inside world `.IMG` files into one shared Hot Pool at the start of each `.IMG`.
   - Order remaining unique chunks spatially (`HBand` horizontal rows) so neighboring map blocks occupy adjacent microSD clusters.
3. **Strict `2048 B` chunk alignment:** Eliminate every unaligned offset inside `.IMG`/`.DIR`/`.LVZ` tables (`new_off % 2048 == 0`) so `UmdStreamThread` performs `0` split/unaligned reads, and verify `new_off + read_sz <= len(img)` (`0` EOF over-read hazards).
4. **Audio header table sync:** If radio/audio `.AT3` headers are cached in a companion table (e.g., `AT3HEDEU.BIN` = `10 × 2048 B` slots), assert exact byte-identity against each `.AT3` file header.
5. **In-place `sceDeflateDecompress` gap simulation (`min_gap >= 16 B`):**
   - Many PSP engines decompress `.DTZ`/`.LVZ` **in-place** (loading compressed bytes at the tail of the output buffer).
   - After recompressing with `7z -mx=9 -mfb=258 -mpass=15` (RFC 1950 zlib stream, verifying `zlib.decompress(comp) == raw`), simulate progressive decompression chunk-by-chunk inside the exact target buffer size (`buf_size`) and confirm the compressed read cursor **never** catches the decompressed write cursor (`min_gap >= 16 B`).

---

## 3. Fast In-Place Pre-Allocated LBA Slot Patching

When iterating on `EBOOT.BIN`, `PARAM.SFO`, or `GAME.DTZ` after an optimized ISO is already built, do **not** repack the entire `1 GiB+` ISO:

- Overwrite inside each file's existing pre-allocated slot (zero-padding trailing slot bytes) as long as `len(new_file) <= slot_size`.
- Update **only** the matching directory record's both-endian `uint32` size field (`off+10` LE, `off+14` BE).
- `fsync` and assert total ISO file size is unchanged. Iteration drops from minutes to `< 0.1 s` while preserving exact SHA-256 of untouched sibling ISOs and custom XMB covers.

---

## 4. Win32 Contiguous Pre-Allocated USB Deployment

Fragmented writes over USB 2.0 destroy random streaming IOPS on PSP microSD cards. Use this exact deployment protocol:

1. **Snapshot protected files before touching `ms0:`:** Record `(st_size, st_mtime_ns)` for all retail ISOs, other games, `ms0:/PSP/SAVEDATA/`, and `ms0:/SEPLUGINS/` (excluding only the target `SETTINGS.TXT` and its `.bak`). Assert snapshot equality after deployment.
2. **Smart up-to-date skip:** For each `(src, dst)`, if `dst` exists with identical byte length, compare local `SHA-256` against unbuffered USB `SHA-256`. Skip rewriting unchanged ISOs (reduces single-ISO sync to ~3 min over USB 2.0).
3. **Contiguous pre-allocation write:**
   ```python
   h = CreateFileW(dst, GENERIC_WRITE, 0, None, CREATE_ALWAYS,
                   FILE_ATTRIBUTE_NORMAL | FILE_FLAG_SEQUENTIAL_SCAN, None)
   SetFilePointerEx(h, total_bytes, byref(pos), FILE_BEGIN)
   SetEndOfFile(h)
   SetFilePointerEx(h, 0, byref(pos), FILE_BEGIN)
   # Sequential 16 MiB WriteFile loop + running SHA-256
   FlushFileBuffers(h)
   CloseHandle(h)
   ```
4. **Hardware unbuffered read-back verification (`FILE_FLAG_NO_BUFFERING`):**
   - Allocate a page-aligned `16 MiB` buffer with `VirtualAlloc` (multiple of `64 KiB` and `4 KiB`).
   - Open `dst` with `FILE_FLAG_NO_BUFFERING | FILE_FLAG_SEQUENTIAL_SCAN` so Windows **cannot** serve stale RAM cache.
   - Read the entire ISO back, compute `SHA-256`, and assert `usb_sha == src_sha` (`[MATCH]`).
5. **Auto-configure `ARK-4` `SETTINGS.TXT`** (one-time `.bak` backup) and remind the user to run **`SELECT → Reset VSH`** after unplugging USB.
