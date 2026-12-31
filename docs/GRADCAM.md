# Grad-CAM — BHD three-class model

The optional explanation is computed for the frozen EfficientNet-B3 BHD
model's predicted class using the original image and the unchanged 224 × 224
validation preprocessing. It takes the gradient of the predicted pre-softmax
logit with respect to the final spatial feature tensor, spatially averages
the gradients per channel, sums the weighted feature maps and applies ReLU.
The nonconstant positive map is min–max normalized, resized to the original
aspect ratio (preview at most 768 px on the longest side), colored with JET
and blended with the original image (40% heatmap). Empty/constant maps are
reported as unavailable, not fabricated.

The classification and enhancement pipelines remain separate and unchanged.
The local-only POST /api/classify/bhd/gradcam uses the verified BHD checkpoint
and the same disposable-worker/upload limits as classification. The client
rejects an explanation if its predicted class or model identity differs
from the displayed result; changing the source or analysis mode clears it.
No model weights are added to Git. The public enhancement-only deployment
remains unchanged.

The map is qualitative and image-relative, not a segmentation, bleaching
percentage, diagnosis, confidence score, or proof that the model is correct.
It does not establish generalization or improve measured classification
accuracy. The binary model is outside this explanation feature's scope.

## Verification

- Web: `cd apps/web && npm test && npm run build`
- Backend (in the existing model environment):
  `AQUAENHANCE_TEST_BHD_MODEL_PATH="$HOME/Desktop/AquaEnhance_Modeller/bhd_three_class_model.pt" python -m pytest tests/test_bhd_classifier.py -q`
- The real-checkpoint test verifies the three sample images, target label
  agreement, PNG metadata and temporary-file cleanup. Inspect resulting
  overlays visually before including examples in the thesis.
