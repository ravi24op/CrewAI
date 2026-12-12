# CrewAI Projects

A collection of Python projects for learning how CrewAI agents divide work, use tools, and hand off results. Each example has its own setup instructions.

## Projects

| Project | What it demonstrates |
| --- | --- |
| [VacAIgent Trip Planner](Trip-Planner-using-CrewAI/) | Three agents compare destinations, research local options, and build an itinerary. |
| [Content Research and Writing](CrewAI-Demo/) | A Streamlit app for researching and drafting articles. |
| [Market Research Crew](market_research_crew/) | A multi-agent market research example. |
| [Research and Blog Crew](research_and_blog_crew/) | A research-to-writing workflow. |
| [Research Crew](research_crew/) | Agent, task, and tool configuration using JSONC. |

## Try the trip planner

Open [VacAIgent on Streamlit](https://ravi24op-trip-planner.streamlit.app/). Expand **API setup** and choose the Jaipur demo to try it without an account or an API key. For a custom itinerary, use your own Gemini or OpenAI key. Search and page-reading integrations are optional.

The [hosted Streamlit version](https://github.com/ravi24op/CrewAI/tree/deploy/trip-planner-web/trip-planner-web) is maintained on a separate deployment branch. For local development, follow the README in the example you want to run. Keep API keys out of Git.

## Upstream credit

VacAIgent is adapted from a project with an [MIT license and copyright notice](Trip-Planner-using-CrewAI/LICENSE). That notice is retained. The examples use the [CrewAI framework](https://github.com/crewAIInc/crewAI).
