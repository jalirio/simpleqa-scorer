
import re

from inspect_ai import Task, task
from inspect_ai.dataset import FieldSpec, hf_dataset
#from inspect_ai.scorer import model_graded_qa
from inspect_ai.scorer import (
    CORRECT, INCORRECT, Score, Target, accuracy, stderr, scorer,)
from inspect_ai.solver import TaskState, generate

@scorer(metrics=[accuracy(), stderr()])
def deterministic_scorer():
    async def score(state: TaskState, target: Target) -> Score:
        answer = state.output.completion
        expected = target.text

# 1. Rare cases (for versions and so)
        TNumber = re.search(r'\d+(?:\.\d+){2,}|\bv\d+\.\d+.*\b', expected)
        if TNumber:
            TNumber = TNumber.group()
            ANumbers = re.findall(r'\d+(?:\.\d+){2,}|\bv\d+\.\d+.*\b', answer)
            ACNumbers = [n for n in ANumbers if n == TNumber]
            correct = bool(ACNumbers)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected answer: {TNumber}. "
                            f"Found: {', '.join(ACNumbers) or 'None'}",
            )

# 2. If target has a date
# 2.0 Define date parts function
        def date_parts(date):
            day = re.search(r'\b\d{1,2}\b', date)
            month = re.search(rf'\b({months})\b', date, re.IGNORECASE)
            year = re.search(r'\b\d{4}\b', date)
            return [(p.group().lower() if p else '0') for p in [day, month, year]]
        months = 'january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sep|october|oct|november|nov|december|dec'
        dateP = rf'\b(?:\d{{4}})?,?\s*(?:\d{{1,2}})?,?\s*(?:{months}),?\s*(?:\d{{1,2}})?,?\s*(?:\d{{4}})?\b'
        TDate = re.search(dateP, expected, re.IGNORECASE)
        if TDate:
# 2.1. Get target date
            TDateP = date_parts(TDate.group())
# 2.2. Get answer dates
            ACDates = []
            ADates = re.findall(dateP, answer, re.IGNORECASE)
            if ADates:
# 2.3. Add correct answer dates to a list
                ACDates = [d for d in ADates if date_parts(d) == TDateP]
            correct = bool(ACDates)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected date: {TDate.group()}. "
                            f"Found: {', '.join(ACDates) or 'None'}",
            )

# 3. If target has at least three times
# 3.0 Define seconds function
        def seconds(time):
            h, m, *s = map(int, time.split(':'))
            s = s[0] if s else 0
            return h * 3600 + m * 60 + s
        TTimes = re.findall(r'\b\d+:\d{2}(?::\d{2})?\b', expected)
        if len(TTimes) >= 3:
# 3.1. Select the smaller and bigger times in target
            TTimesSec = [seconds(t) for t in TTimes]
            min_index = TTimesSec.index(min(TTimesSec))
            max_index = TTimesSec.index(max(TTimesSec))
# 3.2. Extract times from the answer
            ATimes = re.findall(r'\b\d+:\d{2}(?::\d{2})?\b', answer)
# 3.3. Check if any time from the answer falls inside target times interval
            ACTimes = [n for n in ATimes if TTimesSec[min_index] <= seconds(n) <= TTimesSec[max_index]]
            correct = bool(ACTimes)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected range: {TTimes[min_index]} - {TTimes[max_index]}. "
                            f"Found: {', '.join(ACTimes)}",
            )

# 4.  If target has one time
        if len(TTimes) == 1:
            TTime = TTimes[0]
# 4.1. Extract times from the answer
            ATimes = re.findall(r'\b\d+:\d{2}(?::\d{2})?\b', answer)
# 4.2. Check if any time from the answer is the target time
            ACTimes = [n for n in ATimes if seconds(n) == seconds(TTime)]
            correct = bool(ACTimes)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected answer: {TTime}. "
                            f"Found: {', '.join(ACTimes) or 'None'}",
            )

# ! It would be better to check if it has exactly 3 numbers (and contains "acceptable range")
# 5. If target has at least three numbers
        TNumbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', expected)
        TNumbers = [float(n.replace(",", "")) for n in TNumbers]
        if len(TNumbers) >= 3:
# 5.1. Select the smaller and bigger numbers in target
            minimum = min(TNumbers)
            maximum = max(TNumbers)
# 5.2. Extract numbers from the answer
            ANumbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', answer)
            ANumbers = [float(n.replace(",", "")) for n in ANumbers]
# 5.3. Check if any number in the answer is inside target interval
            ACNumbers = [n for n in ANumbers if minimum <= n <= maximum]
            correct = bool(ACNumbers)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected range: {minimum} - {maximum}. "
                            f"Found: {', '.join(map(str, ACNumbers))}",
            )

# 6. If target has one number
        if len(TNumbers) == 1:
            TNumber = float(TNumbers[0])
            ANumbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', answer)
            ANumbers = [float(n.replace(",", "")) for n in ANumbers]
# 6.2. Check if any number from the answer is the target number
            ACNumbers = [n for n in ANumbers if n == TNumber]
            correct = bool(ACNumbers)

            return Score(
                value=CORRECT if correct else INCORRECT,
                answer=answer,
                explanation=f"Expected answer: {TNumber}. "
                            f"Found: {', '.join(map(str, ACNumbers)) or 'None'}",
            )

# 7. Text targets: normalised phrase inclusion
# 7.12 Define a normalisation function
        normalise = lambda s: " ".join(re.findall(r"\w+", s.lower()))
# 7.2. Normalise target and answer
        expected_normalised = normalise(expected)
        answer_normalised = normalise(answer)
# 7.3. Check if answer includes target
        correct = (
            f" {expected_normalised} " in
            f" {answer_normalised} "
        )

        return Score(
            value=CORRECT if correct else INCORRECT,
            answer=answer,
            explanation="Normalised text matching: checked if the target text is included in the answer.",
        )
    return score

@task
def simpleqa_det_scorer():
    return Task(
        dataset=hf_dataset(
            "codelion/SimpleQA-Verified",
            split="train",
            sample_fields=FieldSpec(
                input="problem",
                target="answer",
            ),
        ),
        solver=generate(),
        scorer=deterministic_scorer(),
    )
