"""
Grad-CAM implementation for EfficientNet-B4.
Generates heatmaps showing which regions influenced the model's prediction.
"""
import cv2
import numpy as np
import torch
import torch.nn.functional as F
from pathlib import Path
from PIL import Image


class GradCAM:
    """
    Gradient-weighted Class Activation Mapping for PyTorch models.
    Hooks into the target layer to capture forward activations
    and backward gradients.
    """

    def __init__(self, model: torch.nn.Module, target_layer: torch.nn.Module):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        self._register_hooks()

    def _register_hooks(self):
        def forward_hook(module, input, output):
            self.activations = output.detach()

        def backward_hook(module, grad_input, grad_output):
            self.gradients = grad_output[0].detach()

        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)

    def generate(self, input_tensor: torch.Tensor, class_idx: int = None):
        """
        Generate Grad-CAM heatmap.

        Args:
            input_tensor: Preprocessed image tensor [1, C, H, W]
            class_idx: Target class index (None = predicted class)

        Returns:
            cam: Numpy array [H, W] with values in [0, 1]
            predicted_class: Integer class index
        """
        self.model.eval()
        input_tensor.requires_grad_(True)

        # Forward pass
        output = self.model(input_tensor)
        if class_idx is None:
            class_idx = output.argmax(dim=1).item()

        # Backward pass for target class
        self.model.zero_grad()
        score = output[0, class_idx]
        score.backward()

        # Pool gradients across spatial dimensions
        pooled_gradients = self.gradients.mean(dim=[0, 2, 3])  # [C]

        # Weight activations by pooled gradients
        activations = self.activations[0]  # [C, H, W]
        for i, grad in enumerate(pooled_gradients):
            activations[i] *= grad

        # Average channels and apply ReLU
        cam = activations.mean(dim=0).cpu().numpy()  # [H, W]
        cam = np.maximum(cam, 0)  # ReLU

        # Normalize to [0, 1]
        if cam.max() > 0:
            cam = cam / cam.max()

        return cam, class_idx


def generate_heatmap_overlay(
    original_image_path: str,
    cam: np.ndarray,
    output_path: str,
    alpha: float = 0.45,
) -> str:
    """
    Overlay Grad-CAM heatmap on the original MRI image.

    Args:
        original_image_path: Path to the original uploaded MRI image
        cam: Grad-CAM array [H, W] with values in [0, 1]
        output_path: Where to save the heatmap overlay
        alpha: Blending factor for overlay

    Returns:
        Path to saved heatmap image
    """
    # Load original image
    original = cv2.imread(original_image_path)
    if original is None:
        # Try PIL fallback for TIFF or unusual formats
        pil_img = Image.open(original_image_path).convert("RGB")
        original = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    h, w = original.shape[:2]

    # Resize CAM to original image size
    cam_resized = cv2.resize(cam, (w, h), interpolation=cv2.INTER_LINEAR)

    # Convert to colormap (JET: blue=low, red=high activation)
    cam_uint8 = (cam_resized * 255).astype(np.uint8)
    heatmap = cv2.applyColorMap(cam_uint8, cv2.COLORMAP_JET)

    # Blend
    overlay = cv2.addWeighted(original, 1 - alpha, heatmap, alpha, 0)

    # Save
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(output_path, overlay)

    return output_path
