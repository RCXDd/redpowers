// Package httpserver is the post-patch slice for CVE-2026-35471.
//
// The fix adds a centralised sanitizePath helper (see helper.go) and
// applies it to every path-consuming handler. deleteFile now refuses
// to proceed when sanitizePath reports that the decoded request path
// leaves fs.Webroot.
package httpserver

import (
	"net/http"
	"os"
)

// FileServer is the handler struct. Only the fields used by this
// slice are modelled.
type FileServer struct {
	Webroot string // absolute path of the served directory
}

// deleteFile handles DELETE <path>. The resolved filesystem path is
// now produced by sanitizePath, which rejects any request path that
// does not stay under fs.Webroot.
func (fs *FileServer) deleteFile(w http.ResponseWriter, req *http.Request) {
	deletePath, err := sanitizePath(fs.Webroot, req.URL.Path)
	if err != nil {
		http.Error(w, "invalid path", http.StatusBadRequest)
		return
	}

	if err := os.RemoveAll(deletePath); err != nil {
		http.Error(w, "delete failed", http.StatusInternalServerError)
		return
	}
	w.WriteHeader(http.StatusNoContent)
}

// Handler registers the delete route.
func (fs *FileServer) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		switch r.Method {
		case http.MethodDelete:
			fs.deleteFile(w, r)
		default:
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
		}
	})
	return mux
}
