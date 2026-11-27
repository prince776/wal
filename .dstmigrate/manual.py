# The hand edits after dstmigrate: which World the WAL and its segments
# use, and the directory relative to its filesystem. Each replacement must
# apply exactly once.
import re, sys

def edit(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{path}: {old!r} occurs {n} times")
        s = s.replace(old, new)
    open(path, "w").write(s)

edit("options.go", [
    ('import "os"', 'import (\n\t"os"\n\n\t"github.com/prince776/go-dst-kit/dst"\n)'),
    ("	// BytesPerSync specifies the number of bytes to write before calling fsync.\n	BytesPerSync uint32\n",
     "	// BytesPerSync specifies the number of bytes to write before calling fsync.\n	BytesPerSync uint32\n\n"
     "	// World is the World the WAL runs in: its files, locks and clock.\n"
     "	// Nil is the real World, and DirPath an ordinary path. With a World,\n"
     "	// DirPath is relative to the root of the World's filesystem.\n"
     "	World *dst.World\n"),
])

edit("wal.go", [
    ("	pendingWritesLock dst.Mutex\n}",
     "	pendingWritesLock dst.Mutex\n"
     "	w                 *dst.World // the World the WAL runs in\n"
     "	dir               string     // DirPath, relative to the World's filesystem\n}"),
    ("		pendingWrites: make([][]byte, 0),\n	}\n",
     "		pendingWrites: make([][]byte, 0),\n	}\n"
     "	var err error\n"
     "	if wal.w, wal.dir, err = worldFor(options); err != nil {\n		return nil, err\n	}\n"),
    ("__w.FS().MkdirAll(options.DirPath,", "wal.w.FS().MkdirAll(wal.dir,"),
    ("entries, err := __w.FS().ReadDir(options.DirPath)", "entries, err := wal.w.FS().ReadDir(wal.dir)"),
    ("		segment, err := openSegmentFile(options.DirPath, options.SegmentFileExt,\n			initialSegmentFileID)",
     "		segment, err := openSegmentFile(wal.w, wal.dir, options.SegmentFileExt,\n			initialSegmentFileID)"),
    ("			segment, err := openSegmentFile(options.DirPath, options.SegmentFileExt,\n				uint32(segId))",
     "			segment, err := openSegmentFile(wal.w, wal.dir, options.SegmentFileExt,\n				uint32(segId))"),
    ("		oldName := SegmentFileName(wal.options.DirPath, wal.options.SegmentFileExt, id)\n		newName := SegmentFileName(wal.options.DirPath, ext, id)",
     "		oldName := SegmentFileName(wal.dir, wal.options.SegmentFileExt, id)\n		newName := SegmentFileName(wal.dir, ext, id)"),
])
s = open("wal.go").read()
n = s.count("openSegmentFile(wal.options.DirPath,")
if n != 2:
    sys.exit(f"wal.go: rotate/new-active openSegmentFile calls: {n}")
s = s.replace("openSegmentFile(wal.options.DirPath,", "openSegmentFile(wal.w, wal.dir,")
open("wal.go", "w").write(s)

edit("segment.go", [
    ("type segment struct {\n	id ", "type segment struct {\n	w  *dst.World\n	id "),
    ("func openSegmentFile(dirPath, extName string, id uint32) (*segment, error) {",
     "func openSegmentFile(w *dst.World, dirPath, extName string, id uint32) (*segment, error) {"),
    ("fd, err := __w.FS().OpenFile(", "fd, err := w.FS().OpenFile("),
    ("	return &segment{\n		id: ", "	return &segment{\n		w:  w,\n		id: "),
])

# Tests run on the real World, with ordinary temporary directories.
s = open("segment_test.go").read()
s = re.sub(r"\bopenSegmentFile\(", "openSegmentFileOS(", s)
open("segment_test.go", "w").write(s)

# Candidate fixes and re-inserted bugs, behind dstbugs switches (fix(),
# bug(): always false without the dstbugs build tag).
edit("segment.go", [
    ('''		return nil, fmt.Errorf("seek to the end of segment file %d%s failed: %v", id, extName, err)
	}
''', '''		return nil, fmt.Errorf("seek to the end of segment file %d%s failed: %v", id, extName, err)
	}
	if fix("segment-dir-sync") && offset == 0 {
		// A new segment's name is durable only once its directory is synced.
		if err := dst.SyncDir(w.FS(), dirPath); err != nil {
			return nil, err
		}
	}
'''),
])
edit("wal.go", [
    ("func (wal *WAL) rotateActiveSegment() error {\n	if err := wal.activeSegment.Sync(); err != nil {\n		return err\n	}\n",
     "func (wal *WAL) rotateActiveSegment() error {\n	if !bug(\"no-sync-on-rotate\") {\n		if err := wal.activeSegment.Sync(); err != nil {\n			return err\n		}\n	}\n"),
])
edit("segment.go", [
    ("		// header\n		header := block[chunkOffset : chunkOffset+chunkHeaderSize]\n",
     "		if fix(\"truncate-torn-tail\") && chunkOffset+chunkHeaderSize > size {\n"
     "			return nil, nil, ErrInvalidCRC // a torn header at the end of the file\n		}\n"
     "		// header\n		header := block[chunkOffset : chunkOffset+chunkHeaderSize]\n"),
    ("		// copy data\n		start := chunkOffset + chunkHeaderSize\n",
     "		// copy data\n		start := chunkOffset + chunkHeaderSize\n"
     "		if fix(\"truncate-torn-tail\") && start+int64(length) > size {\n"
     "			return nil, nil, ErrInvalidCRC // a torn chunk at the end of the file\n		}\n"),
])
# buffer-until-sync: appends wait in memory until Sync or Close (reads see
# them), so a process crash loses acknowledged writes: for showing
# rosedb's kill check fails.
edit("segment.go", [
    ("	startupBlock       *startupBlock\n",
     "	startupBlock       *startupBlock\n	buffered           []byte // bug buffer-until-sync: appends not yet written\n"),
    ("	// write the data into underlying file\n	if _, err := seg.fd.Write(buf.Bytes()); err != nil {\n		return err\n	}\n",
     "	if bug(\"buffer-until-sync\") {\n		seg.buffered = append(seg.buffered, buf.Bytes()...)\n		seg.startupBlock.blockNumber = -1\n		return nil\n	}\n"
     "	// write the data into underlying file\n	if _, err := seg.fd.Write(buf.Bytes()); err != nil {\n		return err\n	}\n"),
    ("func (seg *segment) Sync() error {\n	if seg.closed {\n		return nil\n	}\n	return seg.fd.Sync()\n}",
     "func (seg *segment) Sync() error {\n	if seg.closed {\n		return nil\n	}\n	if err := seg.flushBuffered(); err != nil {\n		return err\n	}\n	return seg.fd.Sync()\n}\n\n"
     "func (seg *segment) flushBuffered() error {\n	if len(seg.buffered) == 0 {\n		return nil\n	}\n	_, err := seg.fd.Write(seg.buffered)\n	seg.buffered = nil\n	return err\n}\n\n"
     "// readAt reads from the file, and past its end from the appends still\n// buffered (bug buffer-until-sync).\n"
     "func (seg *segment) readAt(p []byte, off int64) (int, error) {\n	onDisk := seg.Size() - int64(len(seg.buffered))\n"
     "	if len(seg.buffered) == 0 || off+int64(len(p)) <= onDisk {\n		return seg.fd.ReadAt(p, off)\n	}\n"
     "	n := 0\n	if off < onDisk {\n		k, err := seg.fd.ReadAt(p[:onDisk-off], off)\n		if err != nil {\n			return k, err\n		}\n		n = k\n	}\n"
     "	n += copy(p[n:], seg.buffered[off+int64(n)-onDisk:])\n	return n, nil\n}"),
    ("func (seg *segment) Close() error {\n	if seg.closed {\n		return nil\n	}\n\n	seg.closed = true\n	return seg.fd.Close()\n}",
     "func (seg *segment) Close() error {\n	if seg.closed {\n		return nil\n	}\n\n	seg.closed = true\n	if err := seg.flushBuffered(); err != nil {\n		return err\n	}\n	return seg.fd.Close()\n}"),
    ("				_, err := seg.fd.ReadAt(block[0:size], offset)\n", "				_, err := seg.readAt(block[0:size], offset)\n"),
    ("			if _, err := seg.fd.ReadAt(block[0:size], offset); err != nil {\n", "			if _, err := seg.readAt(block[0:size], offset); err != nil {\n"),
])
