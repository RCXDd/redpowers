package httpserver

import (
	"fmt"
	"net/url"
	"path/filepath"
	"strings"
)

// sanitizePath resolves requestPath against root and returns the
// absolute on-disk path only if the result stays under root. Any
// "../"-laden or otherwise-escaping path (including URL-encoded
// variants) produces an error.
//
// This is the containment check missing from the pre-fix deleteFile
// handler. See CVE-2026-35471.
func sanitizePath(root, requestPath string) (string, error) {
	// Defence-in-depth: net/http already percent-decodes req.URL.Path,
	// but in case a double-encoded path slipped through a reverse
	// proxy we decode once more here.
	decoded, err := url.QueryUnescape(requestPath)
	if err != nil {
		decoded = requestPath
	}

	clean := filepath.Clean("/" + strings.TrimLeft(decoded, "/"))
	abs := filepath.Join(root, clean)
	rootClean := filepath.Clean(root)

	if abs != rootClean && !strings.HasPrefix(abs, rootClean+string(filepath.Separator)) {
		return "", fmt.Errorf("path escapes root: %q", requestPath)
	}
	return abs, nil
}
