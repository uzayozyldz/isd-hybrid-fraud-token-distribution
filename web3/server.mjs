import { createReadStream, stat } from "node:fs";
import { createServer } from "node:http";
import { fileURLToPath } from "node:url";
import { extname, join, normalize } from "node:path";

const walletPage = fileURLToPath(new URL("./wallet.html", import.meta.url));
const webRoot = fileURLToPath(new URL("./", import.meta.url));
const port = 4173;
const mimeTypes = {
  ".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8", ".webmanifest": "application/manifest+json; charset=utf-8",
  ".svg": "image/svg+xml"
};

createServer((request, response) => {
  if (request.url === "/" || request.url === "/wallet.html") {
    response.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    createReadStream(walletPage).pipe(response);
    return;
  }

  const pathname = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
  const filename = normalize(join(webRoot, pathname));
  if (!filename.startsWith(webRoot)) {
    response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
    response.end("Forbidden");
    return;
  }
  stat(filename, (error, info) => {
    if (error || !info.isFile()) {
      response.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("Not found");
      return;
    }
    response.writeHead(200, { "Content-Type": mimeTypes[extname(filename)] || "application/octet-stream" });
    createReadStream(filename).pipe(response);
  });
}).listen(port, () => {
  console.log(`ISD mobile wallet is available at http://localhost:${port}`);
});
