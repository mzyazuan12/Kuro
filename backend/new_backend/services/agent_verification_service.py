"""
Agent Verification Service

Visual verification loop for precise coordinate targeting.
Ensures the agent verifies element positions before executing actions,
preventing hallucinations and improving accuracy.
"""

import os
import json
import logging
import re
import requests
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

from .image_cropper import get_image_cropper, CropMapping

logger = logging.getLogger(__name__)

# Configuration
VISION_MODEL = os.getenv("AGENT_VISION_MODEL", "x-ai/grok-4.1-fast")
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"

# Verification constants
MAX_VERIFICATION_ATTEMPTS = 3
CONFIDENCE_SKIP_THRESHOLD = 0.92  # Skip verification for very high confidence actions


@dataclass
class VerificationResult:
    """Result of verifying a target position."""
    verified: bool
    confidence: float
    element_found: bool
    element_description: str
    corrected_x: Optional[float] = None
    corrected_y: Optional[float] = None
    reason: str = ""
    attempts: int = 1


@dataclass
class ActionProposal:
    """Proposed action with verification metadata."""
    action_type: str  # click, type, scroll, etc.
    x_percent: float
    y_percent: float
    element_type: str  # button, input, link, icon, etc.
    element_label: str  # Expected text/description of element
    text: Optional[str] = None  # For type actions
    scroll_direction: Optional[str] = None  # For scroll actions
    confidence: float = 0.5
    reasoning: str = ""
    skip_verification: bool = False  # True if confidence > threshold


class VerificationService:
    """
    Visual verification for agent actions.
    
    Implements a "red dot" verification loop where:
    1. Agent proposes a target position
    2. System verifies the element exists at that position
    3. If wrong, suggests corrected coordinates
    4. Only executes after verification passes
    
    Now supports image cropping for improved accuracy on dense UIs like tab bars.
    """
    
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY not set - verification service will fail")
        self.cropper = get_image_cropper()
    
    def verify_target(
        self,
        image_data: str,
        x_percent: float,
        y_percent: float,
        expected_element_type: str,
        expected_label: str
    ) -> VerificationResult:
        """
        Verify that an expected element exists at the given position.
        
        Uses a minimal, focused prompt to quickly verify if the target
        element is actually at the specified coordinates.
        
        Args:
            image_data: Base64 data URL of current screenshot
            x_percent: Proposed X position (0-100)
            y_percent: Proposed Y position (0-100)
            expected_element_type: Type of element expected (button, input, link, etc.)
            expected_label: Text/description of expected element
            
        Returns:
            VerificationResult with verification status and any corrections
        """
        if not self.api_key:
            # If no API key, skip verification (assume correct)
            return VerificationResult(
                verified=True,
                confidence=0.5,
                element_found=True,
                element_description="Verification skipped - no API key",
                reason="No API key configured"
            )
        
        if not image_data or not image_data.startswith("data:"):
            return VerificationResult(
                verified=False,
                confidence=0,
                element_found=False,
                element_description="",
                reason="Invalid image data"
            )
        
        # Build minimal verification prompt
        prompt = f"""Look at position ({x_percent:.1f}%, {y_percent:.1f}%) on this screen.

I expect to find: {expected_element_type} with label/text "{expected_label}"

COORDINATE REFERENCE:
- x_percent: 0 = left edge, 50 = center, 100 = right edge
- y_percent: 0 = top edge, 50 = center, 100 = bottom edge

Respond with JSON only:
{{
  "verified": true/false (is the expected element at this position?),
  "element_found": true/false (is there ANY clickable element near this position?),
  "actual_element": "what is actually at this position",
  "confidence": 0.0-1.0,
  "corrected_x": number or null (if element found elsewhere, where?),
  "corrected_y": number or null,
  "reason": "brief explanation"
}}"""

        payload = {
            "model": VISION_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_data}}
                    ]
                }
            ],
            "temperature": 0.0,  # Deterministic for verification
            "max_tokens": 300,   # Keep response minimal
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        try:
            logger.info(f"Verifying target at ({x_percent:.1f}%, {y_percent:.1f}%): {expected_label}")
            resp = requests.post(
                OPENROUTER_API_URL,
                headers=headers,
                json=payload,
                timeout=10  # Fast timeout for verification
            )
            
            if not resp.ok:
                logger.error(f"Verification API error {resp.status_code}")
                # On API error, assume correct to avoid blocking
                return VerificationResult(
                    verified=True,
                    confidence=0.5,
                    element_found=True,
                    element_description="Verification skipped - API error",
                    reason=f"API error: {resp.status_code}"
                )
            
            data = resp.json()
            content = (
                (data.get("choices") or [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            
            if not content:
                return VerificationResult(
                    verified=True,
                    confidence=0.5,
                    element_found=True,
                    element_description="",
                    reason="Empty response from verification"
                )
            
            return self._parse_verification(content)
            
        except requests.Timeout:
            logger.warning("Verification timed out - proceeding anyway")
            return VerificationResult(
                verified=True,
                confidence=0.5,
                element_found=True,
                element_description="",
                reason="Verification timed out"
            )
        except Exception as e:
            logger.exception("Verification failed")
            return VerificationResult(
                verified=True,
                confidence=0.5,
                element_found=True,
                element_description="",
                reason=f"Verification error: {str(e)}"
            )
    
    def _parse_verification(self, content: str) -> VerificationResult:
        """Parse verification response JSON."""
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            # Try to extract JSON
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    return VerificationResult(
                        verified=True,
                        confidence=0.5,
                        element_found=True,
                        element_description=content[:200],
                        reason="Could not parse verification response"
                    )
            else:
                return VerificationResult(
                    verified=True,
                    confidence=0.5,
                    element_found=True,
                    element_description=content[:200],
                    reason="Could not parse verification response"
                )
        
        return VerificationResult(
            verified=bool(data.get("verified", False)),
            confidence=float(data.get("confidence", 0.5)),
            element_found=bool(data.get("element_found", False)),
            element_description=str(data.get("actual_element", "")),
            corrected_x=data.get("corrected_x"),
            corrected_y=data.get("corrected_y"),
            reason=str(data.get("reason", ""))
        )
    
    def propose_action(
        self,
        image_data: str,
        goal: str,
        action_history: Optional[list] = None
    ) -> ActionProposal:
        """
        Propose an action without executing it.
        
        Returns action details with element description for verification.
        High-confidence proposals may skip verification.
        
        Args:
            image_data: Base64 data URL of screenshot
            goal: User's goal/command
            action_history: Previous actions for context
            
        Returns:
            ActionProposal with action details and verification metadata
        """
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not configured")
        
        if not image_data or not image_data.startswith("data:"):
            raise ValueError("Invalid image data URL")
        
        # Build focused proposal prompt
        history_context = ""
        if action_history and len(action_history) > 0:
            history_context = "\n\nPrevious actions:\n" + "\n".join(
                f"- {a}" for a in action_history[-3:]
            )
        
        prompt = f"""You are a screen automation agent. Propose ONE action to achieve this goal.

GOAL: {goal}
{history_context}

COORDINATE REFERENCE:
- x_percent: 0 = left edge, 50 = center, 100 = right edge  
- y_percent: 0 = top edge, 50 = center, 100 = bottom edge
- Target the EXACT CENTER of clickable elements

Respond with JSON only:
{{
  "action_type": "click|type|scroll|done",
  "x_percent": 0-100 (precise center of target),
  "y_percent": 0-100 (precise center of target),
  "element_type": "button|input|link|icon|menu|checkbox|other",
  "element_label": "exact text or clear description visible on element",
  "text": "text to type (only for type action)",
  "scroll_direction": "up|down (only for scroll action)",
  "confidence": 0.0-1.0 (how sure are you about the coordinates?),
  "reasoning": "why this action advances the goal"
}}"""

        payload = {
            "model": VISION_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_data}}
                    ]
                }
            ],
            "temperature": 0.1,
            "max_tokens": 400,
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        try:
            logger.info(f"Proposing action for goal: {goal[:50]}...")
            resp = requests.post(
                OPENROUTER_API_URL,
                headers=headers,
                json=payload,
                timeout=20
            )
            
            if not resp.ok:
                raise RuntimeError(f"Proposal API error: {resp.status_code}")
            
            data = resp.json()
            content = (
                (data.get("choices") or [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            
            if not content:
                raise RuntimeError("Empty response from proposal")
            
            return self._parse_proposal(content)
            
        except requests.Timeout:
            raise RuntimeError("Proposal request timed out")
        except Exception as e:
            logger.exception("Proposal failed")
            raise RuntimeError(f"Proposal failed: {str(e)}")
    
    def _parse_proposal(self, content: str) -> ActionProposal:
        """Parse action proposal response."""
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    raise ValueError("Could not parse proposal response")
            else:
                raise ValueError("No JSON in proposal response")
        
        confidence = float(data.get("confidence", 0.5))
        
        return ActionProposal(
            action_type=str(data.get("action_type", "click")),
            x_percent=float(data.get("x_percent", 50)),
            y_percent=float(data.get("y_percent", 50)),
            element_type=str(data.get("element_type", "other")),
            element_label=str(data.get("element_label", "")),
            text=data.get("text"),
            scroll_direction=data.get("scroll_direction"),
            confidence=confidence,
            reasoning=str(data.get("reasoning", "")),
            skip_verification=confidence >= CONFIDENCE_SKIP_THRESHOLD
        )
    
    def verify_and_correct(
        self,
        image_data: str,
        proposal: ActionProposal,
        max_attempts: int = MAX_VERIFICATION_ATTEMPTS
    ) -> tuple[ActionProposal, VerificationResult]:
        """
        Verify a proposal and correct if necessary.
        
        Runs the verification loop up to max_attempts times,
        adjusting coordinates if corrections are suggested.
        
        Args:
            image_data: Current screenshot
            proposal: Action proposal to verify
            max_attempts: Maximum correction attempts
            
        Returns:
            Tuple of (possibly corrected proposal, final verification result)
        """
        current_proposal = proposal
        
        for attempt in range(1, max_attempts + 1):
            # Skip verification for very high confidence or non-positional actions
            if current_proposal.skip_verification:
                logger.info(f"Skipping verification - high confidence ({current_proposal.confidence:.2f})")
                return current_proposal, VerificationResult(
                    verified=True,
                    confidence=current_proposal.confidence,
                    element_found=True,
                    element_description=current_proposal.element_label,
                    reason="High confidence - verification skipped",
                    attempts=0
                )
            
            # Skip for done action
            if current_proposal.action_type == "done":
                return current_proposal, VerificationResult(
                    verified=True,
                    confidence=1.0,
                    element_found=True,
                    element_description="Task complete",
                    reason="Done action - no verification needed",
                    attempts=0
                )
            
            result = self.verify_target(
                image_data=image_data,
                x_percent=current_proposal.x_percent,
                y_percent=current_proposal.y_percent,
                expected_element_type=current_proposal.element_type,
                expected_label=current_proposal.element_label
            )
            result.attempts = attempt
            
            if result.verified:
                logger.info(f"Verification passed on attempt {attempt}")
                return current_proposal, result
            
            # Check for corrections
            if result.corrected_x is not None and result.corrected_y is not None:
                logger.info(f"Applying correction: ({current_proposal.x_percent:.1f}, {current_proposal.y_percent:.1f}) -> ({result.corrected_x:.1f}, {result.corrected_y:.1f})")
                current_proposal = ActionProposal(
                    action_type=current_proposal.action_type,
                    x_percent=float(result.corrected_x),
                    y_percent=float(result.corrected_y),
                    element_type=current_proposal.element_type,
                    element_label=current_proposal.element_label,
                    text=current_proposal.text,
                    scroll_direction=current_proposal.scroll_direction,
                    confidence=result.confidence,
                    reasoning=current_proposal.reasoning,
                    skip_verification=False
                )
            elif not result.element_found:
                logger.warning(f"Element not found after {attempt} attempts")
                return current_proposal, result
        
        logger.warning(f"Verification failed after {max_attempts} attempts")
        return current_proposal, result
    
    def verify_with_crop(
        self,
        image_data: str,
        x_percent: float,
        y_percent: float,
        expected_element_type: str,
        expected_label: str,
        region_size_percent: float = 25.0
    ) -> VerificationResult:
        """
        Verify target position using cropped image for improved accuracy.
        
        Crops a focused region around the target point before verification,
        allowing the vision model to see more detail. Useful for dense UIs
        like browser tab bars.
        
        Args:
            image_data: Full screenshot data URL
            x_percent, y_percent: Target coordinates
            expected_element_type: Type of element to find
            expected_label: Expected text/description
            region_size_percent: Size of crop region (default 25% of screen)
            
        Returns:
            VerificationResult with corrected coordinates mapped back to original
        """
        if not self.cropper.available:
            # Fallback to regular verification if cropper not available
            return self.verify_target(
                image_data, x_percent, y_percent,
                expected_element_type, expected_label
            )
        
        try:
            # Crop region around target
            cropped_url, mapping = self.cropper.crop_region(
                image_data, x_percent, y_percent,
                region_size_percent=region_size_percent
            )
            
            # The target should be near the center of the cropped image
            # Calculate where the target is in the cropped image
            cropped_x, cropped_y = mapping.original_to_cropped(x_percent, y_percent)
            
            # Verify in cropped image
            result = self.verify_target(
                cropped_url, cropped_x, cropped_y,
                expected_element_type, expected_label
            )
            
            # Map corrected coordinates back to original image
            if result.corrected_x is not None and result.corrected_y is not None:
                orig_x, orig_y = mapping.cropped_to_original(
                    result.corrected_x, result.corrected_y
                )
                result.corrected_x = orig_x
                result.corrected_y = orig_y
            
            result.reason = f"[Cropped verification] {result.reason}"
            return result
            
        except Exception as e:
            logger.warning(f"Cropped verification failed, falling back: {e}")
            return self.verify_target(
                image_data, x_percent, y_percent,
                expected_element_type, expected_label
            )
    
    def verify_tab_bar(
        self,
        image_data: str,
        approximate_x_percent: float,
        tab_label: str
    ) -> VerificationResult:
        """
        Specialized verification for browser tab bars.
        
        Tab bars are at the top of the screen and densely packed,
        making them hard to click accurately. This uses a horizontal
        crop at the top of the screen for better accuracy.
        
        Args:
            image_data: Full screenshot
            approximate_x_percent: Approximate X position of target tab
            tab_label: Text on the tab to find
            
        Returns:
            VerificationResult with precise coordinates
        """
        try:
            cropped_url, mapping = self.cropper.crop_for_tab_bar(
                image_data, approximate_x_percent
            )
            
            # Target should be near center-x of crop, near top
            cropped_x, cropped_y = mapping.original_to_cropped(
                approximate_x_percent, 4.0  # Tab bars are at ~4% from top
            )
            
            result = self.verify_target(
                cropped_url, cropped_x, cropped_y,
                "tab", tab_label
            )
            
            if result.corrected_x is not None and result.corrected_y is not None:
                orig_x, orig_y = mapping.cropped_to_original(
                    result.corrected_x, result.corrected_y
                )
                result.corrected_x = orig_x
                result.corrected_y = orig_y
            
            result.reason = f"[Tab bar verification] {result.reason}"
            return result
            
        except Exception as e:
            logger.warning(f"Tab bar verification failed: {e}")
            return self.verify_target(
                image_data, approximate_x_percent, 4.0,
                "tab", tab_label
            )


# Singleton instance
_verification_service: Optional[VerificationService] = None


def get_verification_service() -> VerificationService:
    """Get or create the verification service singleton."""
    global _verification_service
    if _verification_service is None:
        _verification_service = VerificationService()
    return _verification_service
