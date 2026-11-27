#!/usr/bin/env python3
"""
Audio Service - Audio-First Workflow Implementation

Implements the audio-first workflow recommended in instructions.txt:
1. Generate audio from script first
2. Extract precise timing information
3. Provide exact durations for video rendering

This ensures perfect A/V synchronization.
"""

import os
import logging
import subprocess
import tempfile
import json
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from pathlib import Path
import requests

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

try:
    import elevenlabs
    ELEVENLABS_AVAILABLE = True
except ImportError:
    ELEVENLABS_AVAILABLE = False

try:
    from .service_registry import ServiceRegistry, ServiceType
except ImportError:
    try:
        from service_registry import ServiceRegistry, ServiceType
    except ImportError:
        from backend.service_registry import ServiceRegistry, ServiceType

try:
    from backend.language_utils import map_language_for_gtts
except ImportError:
    from language_utils import map_language_for_gtts

logger = logging.getLogger(__name__)

@dataclass
class AudioSegment:
    """Represents a segment of audio with timing information."""
    text: str
    start_time: float
    end_time: float
    duration: float
    file_path: Optional[str] = None

@dataclass
class AudioResult:
    """Result of audio generation with precise timing data."""
    success: bool
    audio_file_path: Optional[str] = None
    total_duration: float = 0.0
    segments: List[AudioSegment] = None
    sample_rate: int = 44100
    channels: int = 1
    error_message: Optional[str] = None

class AudioService:
    """Service for generating audio with precise timing information."""
    
    def __init__(self):
        self.config = ServiceRegistry.get_instance().get_service(ServiceType.CONFIG_SERVICE)
        self.logger = logging.getLogger(__name__)
        
        # Audio generation settings
        self.default_voice_settings = {
            'provider': 'gtts',  # 'gtts', 'elevenlabs'
            'language': 'en',
            'speed': 1.0,
            'pitch': 1.0,
            'voice_id': None
        }
        
        # Ensure audio output directory exists
        if self.config and hasattr(self.config, 'media') and hasattr(self.config.media, 'output_dir'):
            self.audio_dir = Path(self.config.media.output_dir) / "audio"
        else:
            self.audio_dir = Path("output") / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info("✅ AudioService initialized")
        # Deepgram config
        self.deepgram_api_key = os.environ.get("DEEPGRAM_API_KEY", "").strip()
    
    def generate_audio_with_timing(self, script: str, voice_settings: Optional[Dict[str, Any]] = None,
                                 session_id: str = "default") -> AudioResult:
        """Generate audio from script and extract precise timing information."""
        try:
            # Merge voice settings
            settings = {**self.default_voice_settings, **(voice_settings or {})}
            
            self.logger.info(f"Generating audio for script ({len(script)} chars) with {settings['provider']}")
            
            # Split script into segments for better timing control
            segments = self._split_script_into_segments(script)
            
            # Generate audio for each segment
            audio_segments = []
            current_time = 0.0
            
            for i, segment_text in enumerate(segments):
                segment_result = self._generate_segment_audio(
                    segment_text, settings, session_id, i
                )
                
                if segment_result.success:
                    # Get precise duration using ffprobe
                    duration = self._get_audio_duration(segment_result.audio_file_path)
                    
                    audio_segment = AudioSegment(
                        text=segment_text,
                        start_time=current_time,
                        end_time=current_time + duration,
                        duration=duration,
                        file_path=segment_result.audio_file_path
                    )
                    
                    audio_segments.append(audio_segment)
                    current_time += duration
                else:
                    self.logger.warning(f"Failed to generate audio for segment {i}: {segment_result.error_message}")
            
            if not audio_segments:
                return AudioResult(
                    success=False,
                    error_message="Failed to generate any audio segments"
                )
            
            # Merge all segments into final audio file
            final_audio_path = self._merge_audio_segments(audio_segments, session_id)
            
            # Get final audio properties
            total_duration = self._get_audio_duration(final_audio_path)
            sample_rate, channels = self._get_audio_properties(final_audio_path)
            
            # Clean up segment files
            self._cleanup_segment_files(audio_segments)
            
            result = AudioResult(
                success=True,
                audio_file_path=final_audio_path,
                total_duration=total_duration,
                segments=audio_segments,
                sample_rate=sample_rate,
                channels=channels
            )
            
            self.logger.info(f"Audio generation completed. Duration: {total_duration:.2f}s")
            return result
            
        except Exception as e:
            self.logger.error(f"Audio generation failed: {e}")
            return AudioResult(
                success=False,
                error_message=str(e)
            )
    
    def get_precise_timing_data(self, audio_result: AudioResult) -> Dict[str, Any]:
        """Extract precise timing data for video synchronization."""
        if not audio_result.success or not audio_result.segments:
            return {
                'total_duration': 0.0,
                'segment_timings': [],
                'recommended_scene_durations': []
            }
        
        # Calculate recommended scene durations based on audio segments
        scene_durations = []
        for segment in audio_result.segments:
            # Add small buffer for scene transitions
            scene_duration = max(segment.duration, 2.0)  # Minimum 2 seconds per scene
            scene_durations.append(scene_duration)
        
        timing_data = {
            'total_duration': audio_result.total_duration,
            'segment_timings': [
                {
                    'text': segment.text,
                    'start_time': segment.start_time,
                    'end_time': segment.end_time,
                    'duration': segment.duration
                }
                for segment in audio_result.segments
            ],
            'recommended_scene_durations': scene_durations,
            'sample_rate': audio_result.sample_rate,
            'channels': audio_result.channels
        }
        
        return timing_data
    
    def _split_script_into_segments(self, script: str) -> List[str]:
        """Split script into logical segments for timing analysis."""
        # Split by sentences and paragraphs
        import re
        
        # First split by paragraphs
        paragraphs = [p.strip() for p in script.split('\n\n') if p.strip()]
        
        segments = []
        for paragraph in paragraphs:
            # Split long paragraphs by sentences
            sentences = re.split(r'[.!?]+', paragraph)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            # Group sentences into segments of reasonable length
            current_segment = ""
            for sentence in sentences:
                if len(current_segment + sentence) > 200:  # Max 200 chars per segment
                    if current_segment:
                        segments.append(current_segment.strip())
                    current_segment = sentence
                else:
                    if current_segment:
                        current_segment += ". " + sentence
                    else:
                        current_segment = sentence
            
            if current_segment:
                segments.append(current_segment.strip())
        
        # Ensure we have at least one segment
        if not segments:
            segments = [script]
        
        return segments
    
    def _generate_segment_audio(self, text: str, settings: Dict[str, Any], 
                              session_id: str, segment_index: int) -> AudioResult:
        """Generate audio for a single segment."""
        try:
            provider = settings.get('provider', 'gtts')
            
            if provider == 'deepgram' and self.deepgram_api_key:
                return self._generate_deepgram_audio(text, settings, session_id, segment_index)
            elif provider == 'elevenlabs' and ELEVENLABS_AVAILABLE:
                return self._generate_elevenlabs_audio(text, settings, session_id, segment_index)
            elif provider == 'gtts' and GTTS_AVAILABLE:
                return self._generate_gtts_audio(text, settings, session_id, segment_index)
            else:
                # Raise error instead of fallback
                raise RuntimeError(f"TTS provider '{provider}' is not available")
                
        except Exception as e:
            self.logger.error(f"Segment audio generation failed: {e}")
            raise RuntimeError(f"Audio generation failed: {e}")
    
    def _generate_gtts_audio(self, text: str, settings: Dict[str, Any], 
                           session_id: str, segment_index: int) -> AudioResult:
        """Generate audio using Google Text-to-Speech."""
        try:
            language = settings.get('language', 'en')
            
            # Map language for gTTS compatibility
            mapped_language = map_language_for_gtts(language)
            if mapped_language != language:
                self.logger.info(f"Language '{language}' mapped to '{mapped_language}' for gTTS compatibility")
            
            # Create gTTS object
            tts = gTTS(text=text, lang=mapped_language, slow=False)
            
            # Generate filename
            filename = f"audio_{session_id}_segment_{segment_index}.mp3"
            file_path = self.audio_dir / filename
            
            # Save audio file
            tts.save(str(file_path))
            
            return AudioResult(
                success=True,
                audio_file_path=str(file_path)
            )
            
        except Exception as e:
            self.logger.error(f"gTTS generation failed: {e}")
            return AudioResult(
                success=False,
                error_message=str(e)
            )
    
    def _generate_elevenlabs_audio(self, text: str, settings: Dict[str, Any], 
                                 session_id: str, segment_index: int) -> AudioResult:
        """Generate audio using ElevenLabs."""
        try:
            voice_id = settings.get('voice_id', 'default')
            
            # Generate audio using ElevenLabs
            audio = elevenlabs.generate(
                text=text,
                voice=voice_id,
                model="eleven_monolingual_v1"
            )
            
            # Generate filename
            filename = f"audio_{session_id}_segment_{segment_index}.mp3"
            file_path = self.audio_dir / filename
            
            # Save audio file
            with open(file_path, 'wb') as f:
                f.write(audio)
            
            return AudioResult(
                success=True,
                audio_file_path=str(file_path)
            )
            
        except Exception as e:
            self.logger.error(f"ElevenLabs generation failed: {e}")
            return AudioResult(
                success=False,
                error_message=str(e)
            )

    def _generate_deepgram_audio(self, text: str, settings: Dict[str, Any],
                                 session_id: str, segment_index: int) -> AudioResult:
        """Generate audio using Deepgram Aura-2 (Helena) for English.

        Falls back to gTTS if Deepgram returns a non-200 response.
        """
        try:
            if not self.deepgram_api_key:
                raise RuntimeError("DEEPGRAM_API_KEY not set")
            # Model requested by user for English video narration
            model = settings.get('deepgram_model', 'aura-2-helena-en')
            url = f"https://api.deepgram.com/v1/speak?model={model}"
            headers = {
                "Authorization": f"Token {self.deepgram_api_key}",
                "Content-Type": "application/json",
            }
            payload = {"text": text}
            r = requests.post(url, headers=headers, json=payload, timeout=60)
            if r.status_code != 200 or not r.content:
                raise RuntimeError(f"Deepgram TTS failed: {r.status_code}")
            # Determine container from response content-type
            ctype = (r.headers.get('Content-Type') or '').lower()
            ext = 'mp3' if 'mpeg' in ctype else 'wav'
            filename = f"audio_{session_id}_segment_{segment_index}.{ext}"
            file_path = self.audio_dir / filename
            with open(file_path, 'wb') as f:
                f.write(r.content)
            return AudioResult(success=True, audio_file_path=str(file_path))
        except Exception as e:
            # Soft fallback to gTTS
            if GTTS_AVAILABLE:
                try:
                    mapped_language = map_language_for_gtts(settings.get('language', 'en'))
                    tts = gTTS(text=text, lang=mapped_language, slow=False)
                    filename = f"audio_{session_id}_segment_{segment_index}.mp3"
                    file_path = self.audio_dir / filename
                    tts.save(str(file_path))
                    return AudioResult(success=True, audio_file_path=str(file_path))
                except Exception as _:
                    pass
            return AudioResult(success=False, error_message=str(e))
    
    def _generate_fallback_audio(self, text: str, settings: Dict[str, Any], 
                               session_id: str, segment_index: int) -> AudioResult:
        """Generate fallback audio (silence with estimated duration)."""
        try:
            # Estimate duration based on text length (average speaking rate)
            estimated_duration = max(len(text) * 0.05, 1.0)  # ~50ms per character, min 1 second
            
            # Generate filename
            filename = f"audio_{session_id}_segment_{segment_index}.wav"
            file_path = self.audio_dir / filename
            
            # Generate silence using ffmpeg
            cmd = [
                'ffmpeg', '-f', 'lavfi', '-i', f'anullsrc=duration={estimated_duration}:sample_rate=44100:channel_layout=mono',
                '-y', str(file_path)
            ]
            
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                return AudioResult(
                    success=True,
                    audio_file_path=str(file_path)
                )
            else:
                raise Exception(f"FFmpeg failed: {result.stderr}")
                
        except Exception as e:
            self.logger.error(f"Fallback audio generation failed: {e}")
            return AudioResult(
                success=False,
                error_message=str(e)
            )

    def _get_audio_duration(self, file_path: str) -> float:
        """Get precise audio duration using ffprobe."""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_format', str(file_path)
            ]
            
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                duration = float(data['format']['duration'])
                return duration
            else:
                # Fallback estimation
                return 3.0
                
        except Exception as e:
            self.logger.warning(f"Failed to get audio duration: {e}")
            return 3.0  # Fallback duration
    
    def _get_audio_properties(self, file_path: str) -> Tuple[int, int]:
        """Get audio sample rate and channels."""
        try:
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json',
                '-show_streams', str(file_path)
            ]
            
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                audio_stream = data['streams'][0]
                sample_rate = int(audio_stream.get('sample_rate', 44100))
                channels = int(audio_stream.get('channels', 1))
                return sample_rate, channels
            else:
                return 44100, 1
                
        except Exception as e:
            self.logger.warning(f"Failed to get audio properties: {e}")
            return 44100, 1
    
    def _merge_audio_segments(self, segments: List[AudioSegment], session_id: str) -> str:
        """Merge audio segments into final audio file."""
        try:
            # Generate final filename
            final_filename = f"audio_{session_id}_final.wav"
            final_path = self.audio_dir / final_filename
            
            if len(segments) == 1:
                # Single segment, just copy
                import shutil
                shutil.copy2(segments[0].file_path, final_path)
                return str(final_path)
            
            # Multiple segments, concatenate using ffmpeg
            # Create input file list
            input_list_path = self.audio_dir / f"input_list_{session_id}.txt"
            
            with open(input_list_path, 'w') as f:
                for segment in segments:
                    f.write(f"file '{segment.file_path}'\n")
            
            # Concatenate audio files
            cmd = [
                'ffmpeg', '-f', 'concat', '-safe', '0', '-i', str(input_list_path),
                '-c', 'copy', '-y', str(final_path)
            ]
            
            result = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            # Clean up input list
            input_list_path.unlink(missing_ok=True)
            
            if result.returncode == 0:
                return str(final_path)
            else:
                raise Exception(f"Audio concatenation failed: {result.stderr}")
                
        except Exception as e:
            self.logger.error(f"Audio merging failed: {e}")
            # Return first segment as fallback
            return segments[0].file_path if segments else ""
    
    def _cleanup_segment_files(self, segments: List[AudioSegment]):
        """Clean up temporary segment files."""
        for segment in segments:
            if segment.file_path:
                try:
                    Path(segment.file_path).unlink(missing_ok=True)
                except Exception as e:
                    self.logger.warning(f"Failed to cleanup segment file {segment.file_path}: {e}")