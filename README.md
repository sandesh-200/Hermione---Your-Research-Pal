# Hermione

Hermione is a web research assistant built with Streamlit and LangChain. Enter a topic to search the web, read a relevant source, generate a structured research report, and receive a separate critique of the draft. Reports can be downloaded as Markdown.

## Features

- Searches for up to five web results with Tavily.
- Uses a LangChain tool-calling agent to choose and scrape a relevant page.
- Drafts a report with an introduction, key findings, conclusion, and source URLs.
- Reviews the draft with a score, strengths, areas to improve, and a verdict.
- Shows the report and reviewer notes side by side, with raw search and reader output available in an expander.
- Provides a Streamlit interface and a command-line pipeline.

## How it works

The research pipeline runs four steps in order:

1. A search agent uses Tavily to find recent information.
2. A reader agent selects a URL from the search results and retrieves page text.
3. A writer chain combines the search results and scraped text into a report.
4. A critic chain evaluates the report.

Both agents and chains use the `openai/gpt-oss-20b` model through `ChatGroq`. Web searches use Tavily; page content is fetched with `requests` and parsed with Beautiful Soup.

## Requirements

- Python 3.12 or newer
- A Groq API key
- A Tavily API key

Python 3.12 is required by the current `tools.py` string formatting syntax.

## Setup

Create and activate a virtual environment from the project directory:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install the project dependencies, including the app and Groq integration:

```powershell
python -m pip install -r requirements.txt
python -m pip install streamlit langchain-groq
```

The requirements file does not currently list `streamlit` or `langchain-groq`; both are needed to run the project.

Create a `.env` file in the project root with your API keys:

```dotenv
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
```

The application loads these values with `python-dotenv`. Keep `.env` private; it is excluded by `.gitignore`.

## Run the web app

```powershell
streamlit run app.py
```

Open the local address printed by Streamlit. Enter a research topic or choose one of the example topics, then select **Run research**. When the pipeline finishes, the report and reviewer notes appear on the page. Use **Download .md** to save the report. The **Sources and raw agent output** expander shows the search and scraped content returned by the agents.

## Run from the command line

The standalone pipeline can also be run directly:

```powershell
python pipeline.py
```

Enter a topic when prompted. The script prints the search results, scraped content, report, and critique to the terminal. The pipeline function is also available as `run_research_pipeline(topic)` from `pipeline.py`; it returns a dictionary with `search_results`, `scraped_content`, `report`, and `feedback` fields.

## Project files

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit interface and interactive research workflow |
| `agents.py` | Groq model, search and reader agents, report writer, and critic |
| `tools.py` | Tavily web search and webpage scraping tools |
| `pipeline.py` | Command-line entry point and reusable pipeline function |
| `requirements.txt` | Python dependencies for the research pipeline |
| `streamlit/config.toml` | Streamlit theme settings; copy to `.streamlit/config.toml` to use the project theme |

## Notes

- Search and model calls require valid API keys and internet access.
- The reader returns at most 3,000 characters from a page. Some sites may block scraping or return content that is incomplete.
- The app preserves partial pipeline output when a later stage raises an error. Generated reports should be checked against their listed sources before being relied on.
