from typing import Any
from pydantic import BaseModel, HttpUrl, ValidationError
from a2a.server.tasks import TaskUpdater
from a2a.types import Message, TaskState, Part, DataPart
from a2a.utils import get_message_text, new_agent_text_message
from messenger import Messenger
from test_topics import STANDARD_TEST, QUICK_TEST, FULL_TEST
from ground_truth import calculate_accuracy, get_ground_truth
import time
import json


class EvalRequest(BaseModel):
    participants: dict[str, HttpUrl]
    config: dict[str, Any]


class Agent:
    required_roles: list[str] = ["agent"]
    required_config_keys: list[str] = []

    def __init__(self):
        self.messenger = Messenger()

    def validate_request(self, request: EvalRequest) -> tuple[bool, str]:
        missing_roles = set(self.required_roles) - set(request.participants.keys())
        if missing_roles:
            return False, f"Missing roles: {missing_roles}"
        return True, "ok"

    async def run(self, message: Message, updater: TaskUpdater) -> None:
        input_text = get_message_text(message)

        try:
            request: EvalRequest = EvalRequest.model_validate_json(input_text)
            ok, msg = self.validate_request(request)
            if not ok:
                await updater.reject(new_agent_text_message(msg))
                return
        except ValidationError as e:
            await updater.reject(new_agent_text_message(f"Invalid request: {e}"))
            return

        purple_url = str(request.participants["agent"])

        num_tasks = request.config.get("num_tasks", 10)
        test_suite = request.config.get("test_suite", "standard")

        if test_suite == "quick":
            test_cases = QUICK_TEST
        elif test_suite == "full":
            test_cases = FULL_TEST
        else:
            test_cases = STANDARD_TEST

        test_cases = test_cases[:num_tasks]

        await updater.update_status(
            TaskState.working,
            new_agent_text_message(
                f"Starting assessment with {len(test_cases)} test cases"
            ),
        )

        results = []
        start_time = time.time()

        for i, test_case in enumerate(test_cases, 1):
            topic = test_case["topic"]
            expected = test_case["expected_sentiment"]

            await updater.update_status(
                TaskState.working,
                new_agent_text_message(f"[{i}/{len(test_cases)}] Testing: {topic}"),
            )

            try:
                task_start = time.time()
                response = await self.messenger.talk_to_agent(
                    message=f"Analyze sentiment for: {topic}",
                    url=purple_url,
                    new_conversation=True,
                    timeout=120,
                )
                task_elapsed = time.time() - task_start

                result = json.loads(response)
                actual = result.get("sentiment", "unknown")
                confidence = result.get("confidence", 0.0)
                sources = result.get("sources_analyzed", 0)

                accuracy_score = calculate_accuracy(actual, topic)
                correct = actual == expected
                gt = get_ground_truth(topic)

                results.append(
                    {
                        "topic": topic,
                        "expected": expected,
                        "actual": actual,
                        "correct": correct,
                        "score": accuracy_score,
                        "confidence": confidence,
                        "sources": sources,
                        "category": test_case.get("category", "unknown"),
                        "difficulty": test_case.get("difficulty", "medium"),
                        "gt_confidence": gt.get("confidence", 0.0),
                        "time_taken": task_elapsed,
                    }
                )

                status = "✓" if correct else "✗"
                await updater.update_status(
                    TaskState.working,
                    new_agent_text_message(
                        f"  {status} {actual} (conf: {confidence:.0%}, score: {accuracy_score:.2f})"
                    ),
                )

            except Exception as e:
                await updater.update_status(
                    TaskState.working, new_agent_text_message(f"  Error: {str(e)}")
                )
                results.append(
                    {
                        "topic": topic,
                        "expected": expected,
                        "actual": "error",
                        "correct": False,
                        "score": 0.0,
                        "error": str(e),
                        "time_taken": 0.0,
                    }
                )

        elapsed = time.time() - start_time

        total = len(results)
        correct_count = sum(1 for r in results if r.get("correct", False))
        total_score = sum(r["score"] for r in results)

        by_category = {}
        for r in results:
            cat = r.get("category", "unknown")
            if cat not in by_category:
                by_category[cat] = {"total": 0, "correct": 0, "scores": []}
            by_category[cat]["total"] += 1
            if r.get("correct"):
                by_category[cat]["correct"] += 1
            by_category[cat]["scores"].append(r["score"])

        category_stats = {
            cat: {
                "accuracy": data["correct"] / data["total"],
                "average_score": sum(data["scores"]) / len(data["scores"]),
                "total": data["total"],
            }
            for cat, data in by_category.items()
        }

        summary = {
            "total_tests": total,
            "correct": correct_count,
            "accuracy": correct_count / total if total > 0 else 0,
            "average_score": total_score / total if total > 0 else 0,
            "total_time": elapsed,
            "pass_rate": correct_count / total if total > 0 else 0,
        }

        await updater.update_status(
            TaskState.working,
            new_agent_text_message(
                f"Complete: {correct_count}/{total} correct ({summary['accuracy']:.1%})"
            ),
        )

        agentbeats_result = {
            "pass_rate": summary["pass_rate"],
            "time_used": summary["total_time"] / total if total > 0 else 0,
            "max_score": 1.0,
            "details": {
                "summary": summary,
                "by_category": category_stats,
                "results": results,
            },
        }

        await updater.add_artifact(
            parts=[Part(root=DataPart(data=agentbeats_result))],
            name="Evaluation Results",
        )
