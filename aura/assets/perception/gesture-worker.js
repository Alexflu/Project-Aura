// An optional, locally installed model. No remote imports or network fallback.
let recognizer;
self.onmessage = async ({data}) => {
  try {
    if (data.type === "init") {
      const {FilesetResolver, GestureRecognizer} = await import("/vendor/vision_bundle.mjs");
      const vision = await FilesetResolver.forVisionTasks("/vendor/wasm", true);
      recognizer = await GestureRecognizer.createFromOptions(vision, {
        baseOptions: {modelAssetPath: "/vendor/gesture_recognizer.task", delegate: "CPU"},
        runningMode: "VIDEO", numHands: 2,
        minHandDetectionConfidence: .65, minHandPresenceConfidence: .65,
      });
      self.postMessage({type: "ready"});
    } else if (data.type === "frame" && recognizer) {
      try {
        const result = recognizer.recognizeForVideo(data.frame, data.at);
        const scores = result.gestures.flat().filter(g => g.categoryName === "Open_Palm").map(g => g.score);
        self.postMessage({type: "result", score: Math.max(0, ...scores), at: data.at});
      } finally { data.frame.close(); }
    }
  } catch (error) { self.postMessage({type: "error", message: String(error.message || error)}); }
};
