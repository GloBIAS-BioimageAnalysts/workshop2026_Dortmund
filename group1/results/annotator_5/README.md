# **LLM segmentation results**

## **What I did**

I asked two LLM coding agents, **Codex** and **Claude Code**, to segment the cells in the four tubulin (green channel) TIF images from the shared `data` folder.

Each agent was run twice, once with each of the two prompts the group defined:

* **Biologist prompt**:  
* **Analyst prompt**:&nbsp;

## **Folder structure**

```
LLM/
  codex/
    analyst/      # masks, script and handoff notes
    biologist/
  claude_code/
    analyst/
    biologist/
Manual/           # my manual ground-truth annotations (napari), if included
```

&nbsp;