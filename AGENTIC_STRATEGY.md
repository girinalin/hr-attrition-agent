# HR Attrition Strategist Agent — Next Step

## Goal
Build the next generation HR Attrition Strategist Agentic solution with:
- a user-facing HR strategist conversational agent
- tool-enabled reasoning using Browser, Code Interpreter, Memory, and Gateway integrations
- a React frontend for HR stakeholders to converse with the agent in a real-time use case

## Proposed Agent Architecture

### 1. HR Strategist Agent (orchestrator)
- Primary user-facing agent for HR leaders and managers
- Orchestrates specialist tool agents and use-cases
- Maintains session context and adapts recommendations based on HR priorities
- Uses memory to preserve conversation state and employee context

### 2. Attrition Analytics Agent
- Runs statistical risk modeling and employee-level analytics
- Uses Code Interpreter for Python analytics and data science workflows
- Generates risk scores, key drivers, and explainable recommendations

### 3. Market Intelligence Agent
- Uses Browser tool to fetch current compensation benchmarks, attrition trends, and labor-market signals
- Enriches retention recommendations with real-time external signals
- Supports questions such as “How competitive is this role in this market?”

### 4. Employee Memory Agent
- Reads and writes employee-specific context into AgentCore Memory
- Tracks prior interventions, latest pulse-survey signals, and team history
- Enables continuity across HR conversations and repeated reviews

### 5. Compliance / Policy Advisor Agent (optional)
- Provides guardrails for equity, compensation policy, and diversity goals
- Validates recommendations against company policy and local labor regulations

## Required Tools

### Core Tools
- `get_employee_profile(employee_id)`
- `get_employee_history(employee_id)`
- `analyze_attrition_risk(employee_data)`
- `get_employee_sentiment(employee_id)`
- `generate_retention_recommendations(context)`
- `store_analysis_report(employee_id, report)`
- `read_memory(key)`
- `write_memory(key, value)`

### Advanced Tools
- `browser_tool(query)` — for market and competitor research
- `code_interpreter_tool(code)` — for analytics, modeling, and tabular reasoning
- `gateway_tool(request)` — to access HRIS / payroll / survey / Slack / calendar APIs securely
- `knowledge_search_tool(query)` — to search internal HR policy docs, playbook, and FAQs

## Memory Strategy

### Session Memory
- Store the current HR user conversation history and context
- Keep the active employee, problem statement, and preferred retention style

### Employee Memory
- Cache employee profile snapshots and last retention actions
- Persist intervention history, performance trends, and wellbeing notes

### Org Memory
- Capture recent org-level signals such as attrition hotspots, vol metrics, and compensation bands
- Use this for better comparative recommendations

### Market Memory
- Keep a short-lived cache of compensation and attrition trend data fetched by Browser
- Avoid repeated external scraping while still demonstrating real-time capability

## Gateway Design

### Purpose
- Serve the React frontend securely
- Translate UI chat requests into Bedrock AgentCore runtime invocations
- Handle tool event state, streaming, and result aggregation
- Provide HR-specific endpoints for employee context and analysis workflows

### Suggested endpoints
- `POST /api/chat`
  - Receives HR user messages and forwards them to the strategist agent
- `POST /api/analyze`
  - Triggers a focused employee attrition analysis workflow
- `GET /api/employee/{employee_id}`
  - Returns employee context and recent memory snapshots
- `POST /api/tool/execute`
  - Optional: run a specific tool outside the main conversation

## React Frontend

### UI priorities
- Conversational chat interface with HR persona
- Employee selector/sidebar for quick employee context
- Real-time activity indicators for `Browser`, `Code Interpreter`, and `Memory` usage
- Result cards for risk score, sentiment, market benchmark, and recommended actions

### Real-time use case flow
1. HR asks: “What is the attrition risk for employee EMP123?”
2. Agent retrieves profile and memory, runs risk analysis, and fetches market signals
3. Frontend displays a chat response plus insight cards
4. HR follows up: “What should I do this week?”
5. Agent returns prioritized actions and stores the outcome

## Implementation Roadmap

1. Build the gateway backend that connects the frontend with agent runtime
2. Define the new strategist agent orchestration layer in `agent-code/hr_agent.py`
3. Add memory read/write tools and session persistence
4. Scaffold the React chat frontend and connect it to the gateway
5. Demonstrate a live HR use case with market benchmark and retention action recommendations
