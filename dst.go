//dst:simulated

package wal

import (
	"os"
	"path/filepath"

	"github.com/prince776/go-dst-kit/dst"
	"github.com/prince776/go-dst-kit/realworld"
)

// worldFor returns the World the WAL runs in and DirPath relative to the
// root of its filesystem. With no World it is the real World rooted at
// DirPath's parent (created if missing, as MkdirAll did), so DirPath may be
// any ordinary path. (Rooted higher, os.Root refuses absolute symlinks on
// the way, such as macOS's /var.)
func worldFor(o Options) (*dst.World, string, error) {
	if o.World != nil {
		return o.World, o.DirPath, nil
	}
	abs, err := filepath.Abs(o.DirPath)
	if err != nil {
		return nil, "", err
	}
	parent := filepath.Dir(abs)
	if err := os.MkdirAll(parent, os.ModePerm); err != nil { //dst:ok the real World's root
		return nil, "", err
	}
	return realworld.New(realworld.Options{Dir: parent}), filepath.Base(abs), nil
}
