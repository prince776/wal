package wal

// openSegmentFileOS opens a segment in an ordinary directory, on the real
// World (upstream's tests call openSegmentFile with a path).
func openSegmentFileOS(dir, ext string, id uint32) (*segment, error) {
	w, rel, err := worldFor(Options{DirPath: dir})
	if err != nil {
		return nil, err
	}
	return openSegmentFile(w, rel, ext, id)
}
