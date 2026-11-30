/* CSS backgrounds have no error event. Probe candidates with Image, then
 * install the first that loads. A deck change cancels stale callbacks. */
const backgroundArtElements = new Set();
function setBackgroundArt(element, property, sources) {
  backgroundArtElements.add(element);
  const pending = element._backgroundArt || (element._backgroundArt = {});
  const key = JSON.stringify(sources);
  if (pending[property]?.key === key) return;
  const request = { key, sources, loading: true, loaded: false };
  pending[property] = request;
  element.style.removeProperty(property);
  let index = 0;
  function next() {
    if (pending[property] !== request) return;
    if (index >= sources.length) {
      request.loading = false;
      return;
    }
    const url = sources[index++];
    const image = new Image();
    let settled = false;
    function finish(loaded) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (pending[property] !== request) return;
      if (loaded) {
        request.loading = false;
        request.loaded = true;
        element.style.setProperty(property, `url(${JSON.stringify(url)})`);
      } else {
        next();
      }
    }
    // A stalled host must not prevent the independent fallback from loading.
    const timer = setTimeout(() => finish(false), 5000);
    image.onload = () => finish(true);
    image.onerror = () => finish(false);
    image.src = url;
  }
  next();
}

// A tablet can load the page while its network is reconnecting. Exhausting
// the candidates must not leave that seat blank for the rest of the game.
function retryFailedBackgroundArt() {
  for (const element of backgroundArtElements) {
    if (!element.isConnected) {
      backgroundArtElements.delete(element);
      continue;
    }
    for (const [property, request] of Object.entries(element._backgroundArt || {})) {
      if (!request.loading && !request.loaded && request.sources.length) {
        delete element._backgroundArt[property];
        setBackgroundArt(element, property, request.sources);
      }
    }
  }
}
window.addEventListener('online', retryFailedBackgroundArt);
window.addEventListener('pageshow', retryFailedBackgroundArt);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) retryFailedBackgroundArt();
});

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-background-art]').forEach(element => {
    setBackgroundArt(element, '--cmp-art', JSON.parse(element.dataset.backgroundArt));
  });
});
