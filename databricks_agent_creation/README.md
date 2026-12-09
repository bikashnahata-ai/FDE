# Databricks Agent Creation - Mosaic AI Agent Framework

A comprehensive collection of Jupyter notebooks demonstrating the Databricks Mosaic AI Agent Framework for building, testing, and deploying sophisticated tool-calling agents on Databricks.

## Overview

This module teaches how to build production-grade agentic AI systems using the Databricks Mosaic AI Agent Framework. Through a series of progressively complex notebooks, you'll learn to create agents that can call tools, reason about which tools to use, compose multiple tools together, and monitor their behavior in production.

## Learning Path

The notebooks are organized in a progressive learning sequence:

```
1. First tool-calling agent.ipynb
   ↓ (Foundational agent patterns)
   
2. Multi-tool composition.ipynb
   ↓ (Advanced tool orchestration)
   
3. Evaluation before trust.ipynb
   ↓ (Testing and validation)
   
4. Tracing and root-cause.ipynb
   ↓ (Debugging and monitoring)
   
5. Deployment and monitoring.ipynb
   (Production patterns)
```

## Notebooks

### 1. First tool-calling agent.ipynb

**Topics Covered:**
- Basic tool-calling agent architecture
- Tool definition and registration
- LLM integration with tool calling
- Simple agent workflows
- Response parsing and handling
- Error management basics

**Key Concepts:**
- Tool JSON schema definition
- Agent prompt engineering
- Tool execution loop
- Output formatting

**Example Use Cases:**
- Calculator agent
- Weather lookup agent
- Simple information retrieval

**Skills Learned:**
- Define tools with proper schemas
- Create basic agent prompts
- Handle tool calling responses
- Implement simple workflows

---

### 2. Multi-tool composition.ipynb

**Topics Covered:**
- Combining multiple tools in a single agent
- Tool dependency management
- Complex reasoning chains
- Context passing between tools
- State management across tool calls
- Conditional tool execution

**Key Concepts:**
- Multi-tool orchestration
- Tool chaining and sequencing
- Shared context and memory
- Branching logic based on tool results
- Fallback mechanisms

**Example Use Cases:**
- Data analysis pipeline (fetch → analyze → visualize)
- Customer support agent (search → recommend → execute)
- Multi-step data transformation

**Skills Learned:**
- Design multi-step workflows
- Manage dependencies between tools
- Implement conditional logic
- Handle complex state transitions

---

### 3. Evaluation before trust.ipynb

**Topics Covered:**
- Testing agent behavior systematically
- Creating evaluation test sets
- Measuring agent performance
- Validation frameworks
- Regression detection
- Reliability metrics

**Key Concepts:**
- Test case design for agents
- Success criteria definition
- Metric calculation (accuracy, latency, cost)
- Edge case handling
- Baseline establishment

**Example Use Cases:**
- Q&A agent evaluation
- SQL generation validation
- Recommendation accuracy testing
- Latency benchmarking

**Skills Learned:**
- Create comprehensive test sets
- Define meaningful metrics
- Build evaluation pipelines
- Identify failure modes
- Establish baselines for improvement

---

### 4. Tracing and root-cause.ipynb

**Topics Covered:**
- End-to-end agent tracing
- Debugging tool execution
- Performance profiling
- Error root-cause analysis
- LLM call inspection
- Latency analysis

**Key Concepts:**
- Trace data collection
- Call graph visualization
- Token usage tracking
- Error propagation tracing
- Performance bottleneck identification

**Example Use Cases:**
- Debugging failed queries
- Optimizing slow operations
- Understanding LLM decision-making
- Identifying cost drivers

**Skills Learned:**
- Implement comprehensive logging
- Analyze trace data
- Identify performance issues
- Debug LLM reasoning
- Optimize agent workflows

---

### 5. Deployment and monitoring.ipynb

**Topics Covered:**
- Production deployment patterns
- Model serving setup
- Real-time monitoring
- Alerting on failures
- Performance dashboarding
- A/B testing agents
- Rollout strategies

**Key Concepts:**
- API endpoint deployment
- Containerization
- Load balancing
- Health checks
- Canary deployments
- Monitoring dashboards

**Example Use Cases:**
- Deploying agent as REST API
- Multi-agent A/B testing
- Gradual rollout of new agent versions
- Real-time performance monitoring

**Skills Learned:**
- Deploy agents as production services
- Set up monitoring and alerting
- Implement gradual rollouts
- Handle production incidents
- Scale agents for load

---

## Prerequisites

### Environment
- Databricks workspace with Mosaic AI access
- Python 3.10+
- Jupyter notebook environment (Databricks or local)
- Databricks CLI configured

### Skills
- Python programming
- Understanding of LLMs and prompting
- Basic knowledge of REST APIs
- Familiarity with Databricks

### Access
- Databricks workspace access
- LLM model availability (via Databricks or external provider)
- SQL warehouse for data access (optional, for data-centric agents)

## Setup

### 1. Databricks Workspace

Create or access your Databricks workspace at:
```
https://accounts.cloud.databricks.com
```

### 2. Create a Cluster

```python
# In a Databricks notebook
cluster_config = {
    "num_workers": 2,
    "spark_version": "13.3.x-scala2.12",
    "node_type_id": "i3.xlarge",
}
```

Or use the UI to create a cluster with:
- Databricks Runtime 13.3+
- Python 3.10+
- Required libraries (see below)

### 3. Install Dependencies

```python
%pip install databricks-agents databricks-sdk langchain langgraph langsmith
```

Or use a requirements file:
```bash
pip install -r requirements.txt
```

### 4. Environment Variables

Set up Databricks authentication:
```python
import os
os.environ["DATABRICKS_HOST"] = "https://your-workspace.azuredatabricks.net"
os.environ["DATABRICKS_TOKEN"] = "your-personal-access-token"
```

### 5. Download Notebooks

Clone or download all 5 notebooks:
```bash
git clone https://github.com/bikashnahata-ai/FDE.git
cd FDE/databricks_agent_creation
```

## Running the Notebooks

### Option 1: Databricks Workspace

1. Import notebooks into workspace:
   - Upload .ipynb files
   - Use Import Notebook feature in UI

2. Attach to cluster and run cells sequentially

3. Modify examples for your use case

### Option 2: Local Jupyter

```bash
# Install Jupyter
pip install jupyter databricks-connect

# Start Jupyter
jupyter notebook

# Configure Databricks connection
%load_ext databricks.sdk
```

### Option 3: VSCode

1. Install Jupyter extension
2. Create `.python-venv` or `.venv`
3. Open .ipynb files directly
4. Configure Python interpreter

## Key Concepts & Patterns

### Tool Definition

```python
tool_schema = {
    "name": "get_weather",
    "description": "Get current weather for a location",
    "parameters": {
        "type": "object",
        "properties": {
            "location": {
                "type": "string",
                "description": "City name"
            },
            "unit": {
                "type": "string",
                "enum": ["celsius", "fahrenheit"],
                "description": "Temperature unit"
            }
        },
        "required": ["location"]
    }
}
```

### Agent Architecture

```
User Input
    ↓
Agent Prompt + Context
    ↓
LLM Call
    ↓
Tool Selection & Parameters
    ↓
Tool Execution
    ↓
Result Processing
    ↓
(Loop until done) or Output
```

### LangGraph Workflow

```python
from langgraph.graph import StateGraph

graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", tool_node)
graph.add_edge("agent", "tools")
graph.add_conditional_edges(
    "tools",
    should_continue,
    {
        "continue": "agent",
        "end": END
    }
)
```

### Error Handling

```python
try:
    result = tool.execute(params)
except ToolExecutionError as e:
    # Provide error context back to agent
    return f"Tool execution failed: {e.message}"
except ValidationError as e:
    # Return validation feedback
    return f"Invalid parameters: {e.details}"
```

## Best Practices

### 1. Tool Design
- Keep tools focused and single-purpose
- Provide clear, detailed descriptions
- Use proper JSON schemas
- Handle edge cases gracefully
- Return structured results

### 2. Prompting
- Include tool descriptions in system prompt
- Provide few-shot examples
- Use clear reasoning format
- Explain constraints and limitations
- Encourage step-by-step thinking

### 3. Evaluation
- Test before deployment
- Create comprehensive test sets
- Measure multiple dimensions
- Track performance over time
- Monitor production behavior

### 4. Monitoring
- Log all tool executions
- Track latency and costs
- Alert on failures
- Monitor quality metrics
- Analyze agent decisions

### 5. Security
- Validate tool inputs
- Sanitize outputs
- Restrict tool capabilities
- Audit tool usage
- Implement rate limiting

## Advanced Topics

### Multi-Agent Systems
- Agent coordination
- Message passing between agents
- Hierarchical agent structures
- Consensus mechanisms
- Load balancing

### Long-Running Operations
- Async tool execution
- Job status tracking
- Callback mechanisms
- Timeout handling
- Result persistence

### Custom Tool Implementations
- Stateful tools
- Tool authentication
- External service integration
- Caching strategies
- Fallback providers

### Production Deployment
- API endpoint setup
- Container orchestration
- Auto-scaling
- Cost optimization
- Security hardening

## Resources

### Official Documentation
- [Databricks Agents Documentation](https://docs.databricks.com/en/generative-ai/agents/index.html)
- [LangGraph Documentation](https://docs.langchain.com/langgraph)
- [LangChain Documentation](https://docs.langchain.com)
- [Databricks SDK Reference](https://docs.databricks.com/sdk/python/)

### Tutorials & Guides
- Databricks Agent Framework Guide
- LangGraph Tutorial
- Tool-Calling Patterns
- Production Deployment Guide

### Examples & Templates
- Agents in this repository
- Databricks sample agents
- LangChain agent examples
- Community templates

## Troubleshooting

### Import Errors
```python
# Make sure all dependencies are installed
%pip install --upgrade databricks-agents langchain langgraph
```

### Authentication Issues
```python
# Verify credentials
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
w.workspace.get_status("/")  # Should succeed
```

### Tool Execution Failures
- Check tool schema matches implementation
- Verify parameters are correctly formatted
- Review tool error messages
- Add logging to tool functions
- Test tools in isolation first

### LLM Response Issues
- Review prompt formatting
- Check tool descriptions
- Verify few-shot examples
- Adjust temperature/top_p
- Try different model

### Performance Issues
- Profile agent execution
- Identify bottleneck steps
- Optimize slow tools
- Reduce LLM call count
- Cache intermediate results

## Project Structure

```
databricks_agent_creation/
├── First tool-calling agent.ipynb
├── Multi-tool composition.ipynb
├── Evaluation before trust.ipynb
├── Tracing and root-cause.ipynb
├── Deployment and monitoring.ipynb
└── README.md
```

## Next Steps

1. **Start with the first notebook** to understand basic patterns
2. **Follow the learning path** in order for best comprehension
3. **Modify examples** to match your use cases
4. **Build your own agents** following the patterns learned
5. **Deploy to production** using patterns from the final notebooks

## Community & Support

- Databricks Community Forums
- LangChain Discord
- GitHub Issues
- Stack Overflow (databricks tag)

## License

These notebooks are for educational purposes within the Databricks ecosystem.

---

**Technology Stack**: Databricks Mosaic AI, LangGraph, LangChain, Python 3.10+  
**Prerequisites**: Databricks workspace, LLM access  
**Duration**: 2-3 hours for initial run-through, ongoing reference  
**Last Updated**: 2026-12-09
