(() => {
  if (window.__dlptReviewSeekInstalled) return;
  window.__dlptReviewSeekInstalled = true;
  document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-review-seek]');
    if (!button) return;
    const player = button.closest('.completed-passage-review')?.querySelector('audio');
    if (!player) return;
    const seconds = Number(button.dataset.reviewSeek);
    if (!Number.isFinite(seconds) || seconds < 0) return;
    try {
      if (player.readyState < 1) {
        player.load();
        await new Promise((resolve, reject) => {
          player.addEventListener('loadedmetadata', resolve, {once:true});
          player.addEventListener('error', reject, {once:true});
        });
      }
      player.currentTime = Math.min(seconds, player.duration || seconds);
      await player.play();
    } catch (_) { button.textContent = 'Use the recording controls to replay'; }
  });
})();
