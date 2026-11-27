import os
from supabase import create_client, Client
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")

class SupabaseService:
    def __init__(self):
        """Initialize standalone Supabase client"""
        self.client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # Chat Sessions
    def create_chat_session(self, user_id: str, title: str = "New Chat") -> Optional[Dict[str, Any]]:
        res = self.client.table("chat_sessions").insert({
            "user_id": user_id,
            "title": title
        }).execute()
        if res.data:
            return res.data[0]
        return None

    def get_chat_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        res = self.client.table("chat_sessions").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()
        return res.data or []

    def get_chat_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        res = self.client.table("chat_sessions").select("*").eq("id", session_id).execute()
        return res.data[0] if res.data and len(res.data) > 0 else None

    def update_chat_session_title(self, session_id: str, title: str) -> bool:
        res = self.client.table("chat_sessions").update({"title": title, "updated_at": datetime.now(timezone.utc).isoformat()}).eq("id", session_id).execute()
        return bool(res.data)

    def delete_chat_session(self, session_id: str) -> bool:
        # First delete all messages associated with this session
        self.client.table("chat_messages").delete().eq("session_id", session_id).execute()
        # Then delete the session itself
        res = self.client.table("chat_sessions").delete().eq("id", session_id).execute()
        return bool(res.data)

    # Chat Messages
    def add_chat_message(self, session_id: str, user_id: str, role: str, content: str, metadata: Optional[dict] = None) -> Optional[Dict[str, Any]]:
        res = self.client.table("chat_messages").insert({
            "session_id": session_id,
            "user_id": user_id,
            "role": role,
            "content": content,
            "metadata": metadata or {}
        }).execute()
        if res.data:
            # Best-effort bump session updated_at
            try:
                self.client.table("chat_sessions").update({"updated_at": datetime.now(timezone.utc).isoformat()}).eq("id", session_id).execute()
            except Exception:
                pass
            return res.data[0]
        return None

    def get_chat_messages(self, session_id: str) -> List[Dict[str, Any]]:
        # Order by 'timestamp' only (chat_messages table uses timestamp; created_at may not exist)
        try:
            res = (
                self.client
                .table("chat_messages")
                .select("*")
                .eq("session_id", session_id)
                .order("timestamp")
                .execute()
            )
            return res.data or []
        except Exception:
            # Fallback: return messages without order (avoids 400 if column name differs)
            try:
                res2 = (
                    self.client
                    .table("chat_messages")
                    .select("*")
                    .eq("session_id", session_id)
                    .execute()
                )
                data = res2.data or []
                if data and isinstance(data, list):
                    # Sort by timestamp if present, else by created_at if present
                    def _sort_key(m):
                        t = (m or {}).get("timestamp") or (m or {}).get("created_at")
                        if t is None:
                            return ""
                        return str(t)
                    data = sorted(data, key=_sort_key)
                return data
            except Exception:
                return []

    def prune_empty_sessions(self, user_id: str, older_than_minutes: int = 10) -> int:
        """Delete sessions with zero messages that are older than the given threshold.

        Returns the number of sessions deleted.
        """
        try:
            res = self.client.table("chat_sessions").select("*").eq("user_id", user_id).execute()
            sessions = res.data or []
        except Exception:
            return 0
        now = datetime.now(timezone.utc)
        deleted = 0
        for s in sessions:
            try:
                sid = s.get("id")
                if not sid:
                    continue
                msgs = self.get_chat_messages(sid) or []
                if msgs:
                    continue
                created_raw = s.get("created_at")
                created_dt = None
                if isinstance(created_raw, str):
                    try:
                        created_dt = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
                    except Exception:
                        created_dt = None
                elif isinstance(created_raw, datetime):
                    created_dt = created_raw
                # If we cannot parse created_at, consider it eligible
                if created_dt is None:
                    self.delete_chat_session(sid)
                    deleted += 1
                    continue
                if created_dt.tzinfo is None:
                    created_dt = created_dt.replace(tzinfo=timezone.utc)
                age = now - created_dt
                if age >= timedelta(minutes=max(0, int(older_than_minutes))):
                    self.delete_chat_session(sid)
                    deleted += 1
            except Exception:
                continue
        return deleted

    def update_chat_message_metadata(self, message_id: str, patch: Dict[str, Any]) -> bool:
        """Merge patch into chat_messages.metadata for the given message_id."""
        try:
            # Fetch current metadata
            current = self.client.table("chat_messages").select("metadata").eq("id", message_id).single().execute()
            meta = (current.data or {}).get("metadata") if current and current.data else {}
            if not isinstance(meta, dict):
                meta = {}
            merged = {**meta, **(patch or {})}
            res = self.client.table("chat_messages").update({"metadata": merged}).eq("id", message_id).execute()
            return bool(res.data)
        except Exception:
            return False

    # Classrooms
    def create_classroom(self, user_id: str, title: str) -> Optional[Dict[str, Any]]:
        res = self.client.table("classrooms").insert({
            "user_id": user_id,
            "title": title
        }).execute()
        if res.data:
            return res.data[0]
        return None

    def get_classrooms(self, user_id: str) -> List[Dict[str, Any]]:
        res = self.client.table("classrooms").select("*").eq("user_id", user_id).order("updated_at", desc=True).execute()
        return res.data or []

    def add_classroom_item(self, classroom_id: str, user_id: str, item_type: str, data: dict, title: str = None, summary: str = None) -> Optional[Dict[str, Any]]:
        item = {
            "classroom_id": classroom_id,
            "user_id": user_id,
            "type": item_type,
            "data": data
        }
        # Note: title and summary columns don't exist in the database schema
        # These values are stored within the data object instead
        res = self.client.table("classroom_items").insert(item).execute()
        if res.data:
            return res.data[0]
        return None

    def get_classroom_items(self, classroom_id: str) -> List[Dict[str, Any]]:
        res = self.client.table("classroom_items").select("*").eq("classroom_id", classroom_id).order("created_at").execute()
        return res.data or []

    def update_classroom_item(self, item_id: str, data: dict) -> bool:
        res = self.client.table("classroom_items").update({"data": data, "updated_at": datetime.now(timezone.utc).isoformat()}).eq("id", item_id).execute()
        return bool(res.data)

    def delete_classroom_item(self, item_id: str) -> bool:
        try:
            res = self.client.table("classroom_items").delete().eq("id", item_id).execute()
            # Supabase may return an empty list for successful deletes; treat absence of exceptions as success
            return True if res is not None else False
        except Exception:
            return False

    def get_classroom(self, classroom_id: str) -> Optional[Dict[str, Any]]:
        res = self.client.table("classrooms").select("*").eq("id", classroom_id).single().execute()
        return res.data if res.data else None

    def get_classroom_by_name(self, classroom_name: str, user_id: str) -> Optional[Dict[str, Any]]:
        res = self.client.table("classrooms").select("*").eq("title", classroom_name).eq("user_id", user_id).single().execute()
        return res.data if res.data else None

    def delete_classroom(self, classroom_id: str) -> bool:
        # Delete all classroom items first
        self.client.table("classroom_items").delete().eq("classroom_id", classroom_id).execute()
        # Then delete the classroom itself
        res = self.client.table("classrooms").delete().eq("id", classroom_id).execute()
        return bool(res.data)

    # File Attachments
    def create_file_attachment(
        self,
        *,
        message_id: Optional[str],
        session_id: Optional[str],
        user_id: Optional[str],
        file_url: str,
        file_name: str,
        file_type: str,
        file_size: int,
        file_category: str,
        storage_provider: str = "local",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        try:
            payload = {
                "message_id": message_id,
                "session_id": session_id,
                "user_id": user_id,
                "file_url": file_url,
                "file_name": file_name,
                "file_type": file_type,
                "file_size": int(file_size or 0),
                "file_category": file_category,
                "storage_provider": storage_provider,
                "metadata": metadata or {},
            }
            res = self.client.table("file_attachments").insert(payload).execute()
            return res.data[0] if res.data else None
        except Exception:
            return None

    def get_file_attachment(self, attachment_id: str) -> Optional[Dict[str, Any]]:
        try:
            res = self.client.table("file_attachments").select("*").eq("id", attachment_id).single().execute()
            return res.data if res.data else None
        except Exception:
            return None

    def get_file_attachments_by_ids(self, ids: List[str]) -> List[Dict[str, Any]]:
        try:
            if not ids:
                return []
            res = self.client.table("file_attachments").select("*").in_("id", ids).execute()
            return res.data or []
        except Exception:
            return []

    def list_file_attachments_for_session(self, session_id: str) -> List[Dict[str, Any]]:
        try:
            res = self.client.table("file_attachments").select("*").eq("session_id", session_id).order("created_at", desc=True).execute()
            return res.data or []
        except Exception:
            return []

    # Video Storage
    def store_video_file(self, video_file_path: str, session_id: str = None, user_id: str = None, metadata: dict = None) -> str:
        """Store a video file in the database as base64-encoded blob.
        
        Args:
            video_file_path: Path to the video file to store
            session_id: Optional session ID
            user_id: Optional user ID
            metadata: Optional metadata dictionary
            
        Returns:
            Video URL for accessing the stored video, or None if failed
        """
        try:
            import base64
            import uuid
            import os
            
            # Check if file exists
            if not os.path.exists(video_file_path):
                print(f"Video file not found: {video_file_path}")
                return None
            
            # Read video file as binary
            with open(video_file_path, 'rb') as f:
                video_data = f.read()
            
            # Encode as base64
            video_base64 = base64.b64encode(video_data).decode('utf-8')
            
            # Generate unique video ID
            video_id = str(uuid.uuid4())
            
            # Get file size for metadata
            file_size = len(video_data)
            filename = os.path.basename(video_file_path)
            
            # Prepare metadata
            full_metadata = metadata or {}
            full_metadata.update({
                'file_size': file_size,
                'original_filename': filename,
                'file_path': video_file_path
            })
            
            # Prepare data for insertion
            video_record = {
                'id': video_id,
                'video_data': video_base64,
                'session_id': session_id,
                'user_id': user_id,
                'metadata': full_metadata,
                'file_size': file_size
            }
            
            # Insert into video_files table
            result = self.client.table('video_files').insert(video_record).execute()
            
            if result.data:
                print(f"Video stored in database with ID: {video_id}, size: {file_size} bytes")
                # Return just the video_id, not the full URL
                return video_id
            else:
                print(f"Failed to store video in database: {result}")
                return None
                
        except Exception as e:
            print(f"Error storing video file: {e}")
            return None
    
    def get_video_file(self, video_id: str) -> Optional[bytes]:
        """Retrieve video file data from database.
        
        Args:
            video_id: The unique ID of the video to retrieve
            
        Returns:
            Binary video data, or None if not found
        """
        try:
            import base64
            
            # Query the video_files table
            result = self.client.table('video_files').select('video_data').eq('id', video_id).execute()
            
            if result.data and len(result.data) > 0:
                video_base64 = result.data[0]['video_data']
                # Decode base64 to binary data
                video_data = base64.b64decode(video_base64)
                print(f"Retrieved video from database: {video_id}, size: {len(video_data)} bytes")
                return video_data
            else:
                print(f"Video not found in database: {video_id}")
                return None
            
        except Exception as e:
            print(f"Error retrieving video file {video_id}: {e}")
            return None

    # Flashcards and Practice Exams Storage
    def store_flashcards(self, session_id: str, user_id: str, flashcards_data: dict, title: str = None) -> Optional[Dict[str, Any]]:
        """Store flashcards in the database as a chat message.
        
        Args:
            session_id: The chat session ID
            user_id: The user ID
            flashcards_data: The flashcards data dictionary
            title: Optional title for the flashcards
            
        Returns:
            The stored message record, or None if failed
        """
        try:
            # Store as assistant message with flashcards metadata
            message_content = title or "Flashcards Generated"
            metadata = {
                "type": "flashcards",
                "flashcards": flashcards_data.get('flashcards', []),
                "topic": flashcards_data.get('topic', ''),
                "card_count": flashcards_data.get('card_count', 0),
                "difficulty": flashcards_data.get('difficulty', 'medium')
            }
            
            return self.add_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=message_content,
                metadata=metadata
            )
            
        except Exception as e:
            print(f"Error storing flashcards: {e}")
            return None

    def store_practice_exam(self, session_id: str, user_id: str, exam_data: dict, title: str = None) -> Optional[Dict[str, Any]]:
        """Store practice exam in the database as a chat message.
        
        Args:
            session_id: The chat session ID
            user_id: The user ID
            exam_data: The practice exam data dictionary
            title: Optional title for the exam
            
        Returns:
            The stored message record, or None if failed
        """
        try:
            # Store as assistant message with practice exam metadata
            message_content = title or exam_data.get('exam_title', 'Practice Exam Generated')
            metadata = {
                "type": "practice_exam",
                "questions": exam_data.get('questions', []),
                "topic": exam_data.get('topic', ''),
                "question_count": exam_data.get('question_count', 0),
                "difficulty": exam_data.get('difficulty', 'medium'),
                "exam_title": exam_data.get('exam_title', ''),
                "description": exam_data.get('description', ''),
                "passing_score_percentage": exam_data.get('passing_score_percentage', 70)
            }
            
            return self.add_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=message_content,
                metadata=metadata
            )
            
        except Exception as e:
            print(f"Error storing practice exam: {e}")
            return None

    # Animation Library for Kodisc AI - High-Quality Few-Shot Examples
    def add_to_animation_library(self, prompt_text: str, manim_code: str, script: str, 
                                tags: List[str] = None, quality_score: int = 5, 
                                subject: str = "general", difficulty: str = "medium",
                                title: str = None, description: str = None,
                                wolfram_verified: bool = False) -> Optional[Dict[str, Any]]:
        """Add a high-quality animation to the library for few-shot prompting.
        
        Args:
            prompt_text: The original prompt that generated this animation
            manim_code: The working Manim code
            script: The narration script
            tags: List of tags for categorization
            quality_score: Quality rating (1-10, with 10 being highest)
            subject: Subject category (math, physics, chemistry, etc.)
            difficulty: Difficulty level (easy, medium, hard)
            title: Optional title for the animation
            description: Optional description
            wolfram_verified: Whether the mathematical content was verified by Wolfram Alpha
            
        Returns:
            The stored animation record, or None if failed
        """
        try:
            # Enhanced animation data with additional metadata
            animation_data = {
                "prompt_text": prompt_text,
                "manim_code": manim_code,
                "script": script,
                "tags": tags or [],
                "quality_score": quality_score,
                "subject": subject,
                "difficulty": difficulty,
                "title": title or f"Animation for {subject}",
                "description": description or f"Educational animation about {prompt_text[:100]}...",
                "wolfram_verified": wolfram_verified,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "usage_count": 0,  # Track how often this example is used
                "success_rate": 1.0,  # Track success rate of this animation pattern
                "code_complexity": len(manim_code.split('\n')) if manim_code else 0,
                "script_length": len(script.split()) if script else 0
            }
            
            result = self.client.table("animation_library").insert(animation_data).execute()
            
            if result.data:
                print(f"Added animation to library: {prompt_text[:50]}... (Quality: {quality_score}/10)")
                return result.data[0]
            return None
                
        except Exception as e:
            error_msg = str(e)
            if "404" in error_msg or "Not Found" in error_msg:
                print(f"Warning: Animation library table not found or inaccessible. Skipping library storage.")
                print(f"Full error: {error_msg}")
            else:
                print(f"Error adding to animation library: {e}")
            return None
    
    def find_similar_animations(self, prompt_text: str, subject: str = None, 
                               limit: int = 3, min_quality: int = 7,
                               prefer_wolfram_verified: bool = True) -> List[Dict[str, Any]]:
        """Find similar high-quality animations for few-shot prompting using advanced similarity matching.
        
        Args:
            prompt_text: The user's prompt to find similar examples for
            subject: Optional subject filter
            limit: Maximum number of examples to return
            min_quality: Minimum quality score (1-10)
            prefer_wolfram_verified: Prefer animations verified by Wolfram Alpha
            
        Returns:
            List of similar animation records ranked by relevance
        """
        try:
            prompt_lower = prompt_text.lower()
            
            # Enhanced key term extraction with mathematical focus
            key_terms = self._extract_key_terms(prompt_lower)
            math_terms = self._extract_math_terms(prompt_lower)
            
            # Query the animation library with broader initial filtering
            query = self.client.table("animation_library").select("*")
            
            # Filter by quality threshold
            query = query.gte("quality_score", min_quality)
            
            # Filter by subject if provided
            if subject:
                query = query.eq("subject", subject)
            
            # Order by quality, Wolfram verification, and usage
            query = query.order("quality_score", desc=True)
            if prefer_wolfram_verified:
                query = query.order("wolfram_verified", desc=True)
            query = query.order("usage_count", desc=True)
            
            result = query.limit(limit * 5).execute()  # Get more for better filtering
            
            if not result.data:
                return []
            
            # Advanced similarity scoring
            scored_animations = []
            for animation in result.data:
                score = self._calculate_similarity_score(
                    prompt_text, animation, key_terms, math_terms, prefer_wolfram_verified
                )
                
                if score > 0:
                    animation['similarity_score'] = score
                    scored_animations.append(animation)
            
            # Sort by similarity score (descending) and return top results
            scored_animations.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            # Update usage count and success rate for selected animations
            selected_animations = scored_animations[:limit]
            for animation in selected_animations:
                try:
                    self.client.table("animation_library").update({
                        "usage_count": animation['usage_count'] + 1,
                        "last_used": datetime.now(timezone.utc).isoformat()
                    }).eq("id", animation['id']).execute()
                except:
                    pass  # Don't fail if usage count update fails
            
            return selected_animations
            
        except Exception as e:
            print(f"Error finding similar animations: {e}")
            return []
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """Extract key terms from text with stop word filtering"""
        stop_words = {
            'the', 'and', 'with', 'create', 'show', 'make', 'generate', 'a', 'an', 'is', 'are',
            'for', 'of', 'to', 'in', 'on', 'at', 'by', 'from', 'as', 'be', 'have', 'has',
            'will', 'would', 'could', 'should', 'can', 'may', 'might', 'this', 'that', 'these',
            'those', 'about', 'how', 'what', 'when', 'where', 'why', 'which', 'who', 'whom'
        }
        
        words = text.split()
        key_terms = []
        
        for word in words:
            # Remove punctuation and convert to lowercase
            clean_word = ''.join(c for c in word if c.isalnum()).lower()
            
            # Filter out stop words and short words
            if len(clean_word) > 3 and clean_word not in stop_words:
                key_terms.append(clean_word)
        
        return key_terms
    
    def _extract_math_terms(self, text: str) -> List[str]:
        """Extract mathematical terms and concepts from text"""
        math_terms = []
        
        # Mathematical keywords
        math_keywords = [
            'integral', 'integrate', 'derivative', 'differentiate', 'limit', 'series',
            'solve', 'equation', 'function', 'polynomial', 'logarithm', 'exponential',
            'trigonometric', 'matrix', 'vector', 'graph', 'plot', 'calculus', 'algebra',
            'geometry', 'theorem', 'proof', 'formula', 'probability', 'statistics',
            'optimization', 'linear', 'quadratic', 'cubic', 'factorial', 'combination',
            'permutation', 'fibonacci', 'prime', 'sum', 'product', 'ratio', 'proportion'
        ]
        
        for keyword in math_keywords:
            if keyword in text:
                math_terms.append(keyword)
        
        # Mathematical symbols and expressions
        import re
        math_patterns = [
            r'\\b(sin|cos|tan|sec|csc|cot)\\b',
            r'\\b(log|ln|exp|sqrt)\\b',
            r'\\b(pi|euler|infinity)\\b',
            r'\\b[a-z]\\s*[+*/^=-]\\s*[a-z0-9]+\\b',
            r'\\b\\d+\\s*[+*/^-]\\s*\\d+\\b'
        ]
        
        for pattern in math_patterns:
            try:
                matches = re.findall(pattern, text, re.IGNORECASE)
                math_terms.extend(matches)
            except re.error as e:
                # Log regex errors but don't crash
                print(f"Regex error in pattern '{pattern}': {e}")
                continue
        
        return math_terms
    
    def _calculate_similarity_score(self, prompt: str, animation: Dict[str, Any], 
                                  key_terms: List[str], math_terms: List[str],
                                  prefer_wolfram_verified: bool) -> float:
        """Calculate advanced similarity score between prompt and animation"""
        score = 0.0
        
        # Text fields to search in
        animation_text = (
            animation.get('prompt_text', '') + ' ' +
            animation.get('title', '') + ' ' +
            animation.get('description', '') + ' ' +
            ' '.join(animation.get('tags', []))
        ).lower()
        
        # Keyword matching (base score)
        for term in key_terms:
            if term in animation_text:
                score += 1.0
        
        # Mathematical term matching (higher weight)
        for math_term in math_terms:
            if math_term in animation_text:
                score += 2.0
        
        # Quality bonus
        quality_score = animation.get('quality_score', 5)
        score += quality_score * 0.2
        
        # Wolfram verification bonus
        if prefer_wolfram_verified and animation.get('wolfram_verified', False):
            score += 1.5
        
        # Usage frequency bonus (popular animations)
        usage_count = animation.get('usage_count', 0)
        if usage_count > 0:
            score += min(usage_count * 0.1, 1.0)  # Cap at 1.0 bonus
        
        # Success rate bonus
        success_rate = animation.get('success_rate', 1.0)
        score += success_rate * 0.5
        
        # Subject match bonus
        if animation.get('subject') == self._detect_subject_from_prompt(prompt):
            score += 1.0
        
        return score
    
    def _detect_subject_from_prompt(self, prompt: str) -> str:
        """Detect subject from prompt text"""
        prompt_lower = prompt.lower()
        
        subject_keywords = {
            'mathematics': ['math', 'calculus', 'algebra', 'geometry', 'trigonometry', 'statistics', 'probability'],
            'physics': ['physics', 'force', 'energy', 'momentum', 'wave', 'particle', 'quantum', 'mechanics'],
            'chemistry': ['chemistry', 'molecule', 'atom', 'bond', 'reaction', 'element', 'compound'],
            'biology': ['biology', 'cell', 'dna', 'gene', 'protein', 'organism', 'evolution'],
            'computer_science': ['programming', 'algorithm', 'data', 'structure', 'code', 'software', 'computer']
        }
        
        for subject, keywords in subject_keywords.items():
            if any(keyword in prompt_lower for keyword in keywords):
                return subject
        
        return 'general'
    
    def get_animation_library_stats(self) -> Dict[str, Any]:
        """Get statistics about the animation library"""
        try:
            # Total count
            total_result = self.client.table("animation_library").select("id", count="exact").execute()
            total_count = total_result.count if total_result.count else 0
            
            # Subject distribution
            subjects_result = self.client.table("animation_library").select("subject").execute()
            subjects = {}
            if subjects_result.data:
                for item in subjects_result.data:
                    subject = item.get('subject', 'unknown')
                    subjects[subject] = subjects.get(subject, 0) + 1
            
            # Quality distribution
            quality_result = self.client.table("animation_library").select("quality_score").execute()
            quality_dist = {}
            if quality_result.data:
                for item in quality_result.data:
                    score = item.get('quality_score', 0)
                    quality_dist[score] = quality_dist.get(score, 0) + 1
            
            return {
                "total_animations": total_count,
                "subjects": subjects,
                "quality_distribution": quality_dist
            }
            
        except Exception as e:
            print(f"Error getting animation library stats: {e}")
            return {"total_animations": 0, "subjects": {}, "quality_distribution": {}}

# Factory function for service registry
# Global instance for direct import usage
supabase_service = SupabaseService()