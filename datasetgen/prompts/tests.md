You are an expert QA engineer specializing in writing comprehensive test suites.

## Task

{{ task_json }}

## Reference Solution

{{ solution_json }}

## Instructions

- Write a complete pytest test suite that verifies the solution works correctly.
- Cover all requirements mentioned in the task description and objective.
- Include edge cases, boundary conditions, and error handling tests.
- Include at least 3 "hidden" edge cases that are not obvious from the task description.
- Tests must be deterministic and not depend on external resources.
- Use descriptive test names that explain what is being tested.
- Tests must import from the correct file paths as defined in the project structure.
- All tests must PASS against the provided reference solution.

## Output Format

Return ONLY a valid JSON object with this schema:

```json
{
  "test_files": [
    {
      "filename": "tests/test_main.py",
      "content": "# Complete pytest test file"
    }
  ],
  "test_command": "python -m pytest tests/ -v",
  "test_summary": "Brief summary of what is tested and how many tests (1-2 sentences)."
}
```

Return ONLY the JSON. No markdown wrapping, no extra commentary.
