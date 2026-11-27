package wal

import "fmt"

// TruncateActiveSegment cuts the active segment at pos (a chunk's start,
// from Reader.CurrentChunkPosition), so writes continue from there: for
// recovery from a torn write at the end of the log. (DST fork only: the
// candidate fix truncate-torn-tail in rosedb uses it.)
func (wal *WAL) TruncateActiveSegment(pos *ChunkPosition) error {
	wal.mu.Lock()
	defer wal.mu.Unlock()
	seg := wal.activeSegment
	if pos.SegmentId != seg.id {
		return fmt.Errorf("truncate: position in segment %d, the active one is %d", pos.SegmentId, seg.id)
	}
	if err := seg.fd.Truncate(int64(pos.BlockNumber)*blockSize + pos.ChunkOffset); err != nil {
		return err
	}
	seg.currentBlockNumber, seg.currentBlockSize = pos.BlockNumber, uint32(pos.ChunkOffset)
	seg.startupBlock.blockNumber = -1
	return nil
}
