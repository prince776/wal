//dst:simulated

package wal

import (
	"path/filepath"

	"github.com/prince776/go-dst-kit/dst"
	"github.com/prince776/go-dst-kit/realworld"
)

// worldFor returns the World the WAL runs in and DirPath relative to the
// root of its filesystem. With no World it is the real World, rooted at
// the volume holding DirPath, so DirPath may be any ordinary path.
func worldFor(o Options) (*dst.World, string, error) {
	if o.World != nil {
		return o.World, o.DirPath, nil
	}
	abs, err := filepath.Abs(o.DirPath)
	if err != nil {
		return nil, "", err
	}
	root := filepath.VolumeName(abs) + string(filepath.Separator)
	rel, err := filepath.Rel(root, abs)
	if err != nil {
		return nil, "", err
	}
	return realworld.New(realworld.Options{Dir: root}), rel, nil
}
