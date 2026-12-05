from __future__ import annotations

import asyncio
import json
import os
import sys

import rip_image.mcp_server as server

REQUIRED_TOOLS = {
    "analyse_image",
    "analyse_composition",
    "analyse_lighting",
    "analyse_camera",
    "analyse_colors",
    "analyse_quality",
    "generate_image_prompt",
    "generate_negative_prompt",
    "export_prompt_txt",
    "export_analysis",
}


def test_tool_inventory_and_schemas():
    async def check():
        tools = await server.mcp.list_tools()
        assert {tool.name for tool in tools} == REQUIRED_TOOLS
        for tool in tools:
            assert tool.description
            assert "image_path" in tool.inputSchema["properties"]
        export = next(tool for tool in tools if tool.name == "export_analysis")
        assert "output_dir" in export.inputSchema["properties"]

    asyncio.run(asyncio.wait_for(check(), timeout=60))


def test_tool_calls(sample_image, semantic_dict, tmp_path):
    colors = server.analyse_colors(sample_image)
    assert colors["ok"] is True
    assert colors["result"]["dominant_colors"]
    assert colors["counts"]["observed"] >= 1

    prompt = server.generate_image_prompt(sample_image, semantic=semantic_dict)
    assert prompt["ok"] is True
    assert prompt["quality"]["passed"] is True
    assert "terracotta" in prompt["universal"]
    assert prompt["semantic_available"] is True

    negative = server.generate_negative_prompt(sample_image)
    assert negative["ok"] is True
    assert "different subject" in negative["negative"]

    out = tmp_path / "mcp-export"
    exported = server.export_analysis(sample_image, str(out), semantic=semantic_dict)
    assert exported["ok"] is True
    assert (out / "IMAGE.md").is_file()
    assert (out / "analysis.json").is_file()
    assert (out / "report.html").is_file()

    prompts = tmp_path / "mcp-prompts"
    prompt_files = server.export_prompt_txt(sample_image, str(prompts), semantic=semantic_dict)
    assert prompt_files["ok"] is True
    assert (prompts / "image_prompt.txt").is_file()


def test_tool_error_envelope(tmp_path):
    result = server.analyse_quality(str(tmp_path / "missing.png"))
    assert result["ok"] is False
    assert result["code"] == "input_error"
    assert "not found" in result["error"]


def test_invalid_semantic_returns_input_error(sample_image):
    result = server.analyse_image(sample_image, semantic={})
    assert result["ok"] is False
    assert result["code"] == "input_error"


def test_mcp_extra_features_in_prompt(sample_image, semantic_dict):
    prompt = server.generate_image_prompt(
        sample_image,
        semantic=semantic_dict,
        extra_features="soft morning mist over the table",
    )
    assert prompt["ok"] is True
    assert prompt["mode"] == "text"
    assert prompt["extra_features"] == "soft morning mist over the table"
    assert "soft morning mist over the table" in prompt["universal"]
    assert "reference image" not in prompt["universal"].lower()
    assert "extra features" in prompt["addon_question"].lower()


def test_stdio_server_lists_and_calls(sample_image):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def check():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "rip_image.mcp_server"],
            cwd=str(os.path.dirname(os.path.dirname(__file__))),
            env=dict(os.environ),
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert {tool.name for tool in tools.tools} == REQUIRED_TOOLS
                result = await session.call_tool("analyse_quality", {"image_path": sample_image})
                assert result.isError is False
                payload = result.structuredContent
                assert payload["ok"] is True
                assert payload["module"] == "quality"

    asyncio.run(asyncio.wait_for(check(), timeout=180))
