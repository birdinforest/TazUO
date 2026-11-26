export function shouldScheduleWorldGumpRender(input = {}) {
  if (input.reason === "world-gump-projection-action") {
    return false;
  }
  if (!input.wasWorldReady || !input.wasWorldScreen) {
    return true;
  }
  if (input.previousGeneration === null || input.previousGeneration === undefined
    || input.currentGeneration === null || input.currentGeneration === undefined) {
    return true;
  }
  return String(input.previousGeneration) !== String(input.currentGeneration);
}
