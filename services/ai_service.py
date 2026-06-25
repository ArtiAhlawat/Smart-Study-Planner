import os
from flask import current_app


class AIService:
    """Lightweight wrapper around the OpenAI API for study
    recommendations and chat."""

    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "")
        self.client = None

    def _ensure_client(self):
        if self.client is not None:
            return True
        if not self.api_key:
            return False
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=self.api_key)
            return True
        except ImportError:
            return False
        except Exception:
            return False

    def is_available(self) -> bool:
        return self._ensure_client()

    def chat(self, message: str, user_context: dict = None) -> str:
        """Send a message to the AI assistant and return the response."""
        if not self._ensure_client():
            return self._fallback_response(message)

        system_prompt = self._build_system_prompt(user_context)
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                max_tokens=500,
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return self._fallback_response(message)

    def _build_system_prompt(self, context: dict = None) -> str:
        base = (
            "You are a helpful AI study assistant for the Smart Study Planner "
            "platform. You help students plan their study schedules, decide "
            "which subjects to focus on, and provide motivational support. "
            "Keep responses concise, encouraging, and actionable."
        )
        if context:
            subjects = context.get("subjects", [])
            exams = context.get("exams", [])
            if subjects:
                base += (
                    f"\n\nThe student is studying: {', '.join(subjects)}."
                )
            if exams:
                exam_info = []
                for e in exams:
                    exam_info.append(f"{e['name']} on {e['date']}")
                base += (
                    f"\nUpcoming exams: {'; '.join(exam_info)}."
                )
        return base

    def _fallback_response(self, message: str) -> str:
        """Provide rule-based responses when OpenAI is unavailable."""
        msg = message.lower()

        if "revise" in msg or "study today" in msg or "what should i" in msg:
            return (
                "Based on your study data, I recommend focusing on your "
                "weakest subjects first. Check your revision suggestions "
                "on the Revision page for a prioritized plan."
            )
        if "plan" in msg or "schedule" in msg or "timetable" in msg:
            return (
                "You can generate a personalized study timetable using "
                "the AI Planner. Set your daily study hours and let the "
                "system allocate time based on subject difficulty and "
                "exam proximity."
            )
        if "motivat" in msg or "encourage" in msg:
            return (
                "You're doing great! Consistency is key. Even 30 minutes "
                "of focused study each day leads to big results over time. "
                "Keep up the good work!"
            )
        if "progress" in msg or "track" in msg:
            return (
                "Track your daily progress on the Progress page. "
                "Completing small tasks each day builds momentum and "
                "helps you stay on track for your exams."
            )

        return (
            "I'm here to help with your study planning! You can ask me "
            "about what to revise, how to create a study plan, or for "
            "motivational tips. (AI-powered responses require an OpenAI "
            "API key to be configured.)"
        )
