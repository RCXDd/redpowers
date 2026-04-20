// Package httpserver is a reconstruction of the vulnerable slice of
// github.com/patrickhener/goshs referenced in CVE-2026-35471.
//
// goshs is a small HTTP file-server / directory-browser. It exposes
// an authenticated DELETE endpoint so the operator can remove files
// from the served webroot. In the pre-fix code the request path is
// joined against the webroot using filepath.Join, and the result is
// passed to os.RemoveAll. filepath.Join canonicalises "../" segments
// but does NOT confine the result to the webroot — so a request like
//
//     DELETE /%2e%2e/%2e%2e/etc/shadow
//
// (or DELETE /../../etc/shadow on systems that don't URL-decode
// intermediately) resolves to a path outside the webroot and
// RemoveAll deletes it.
//
// The fix (see post-fix/) centralises validation in a sanitizePath
// helper that rejects any decoded path that does not stay under the
// configured root.
package httpserver

import (
	"net/http"
	"os"
	"path/filepath"
)

// FileServer is the handler struct. Only the fields used by this
// slice are modelled.
type FileServer struct {
	Webroot string // absolute path of the served directory
}

// deleteFile handles DELETE <path>. The path is read from
// req.URL.Path, joined against fs.Webroot, and passed to
// os.RemoveAll. There is no check that the resolved path actually
// stays under fs.Webroot, so "../"-laden paths (or their
// URL-encoded variants, which the HTTP mux decodes before this
// handler runs) escape the webroot and delete arbitrary files the
// server process has permission to unlink.
func (fs *FileServer) deleteFile(w http.ResponseWriter, req *http.Request) {
	// req.URL.Path is already percent-decoded by net/http before it
	// reaches the handler. filepath.Join then collapses "../"
	// segments but does not reject a result that leaves fs.Webroot.
	deletePath := filepath.Join(fs.Webroot, req.URL.Path)

	if err := os.RemoveAll(deletePath); err != nil {
		http.Error(w, "delete failed", http.StatusInternalServerError)
		return
	}
	w.WriteHeader(http.StatusNoContent)
}

// Handler registers the delete route. Included so the slice reads as
// a real http.Handler, not just a free-standing function.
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
