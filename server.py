import base64
import shutil
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, TextContent, EmbeddedResource, BlobResourceContents
from harmony_engine import core_generate_harmony

mcp = FastMCP("AI Harmony Agent")
SERVER_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = SERVER_DIR / "output"
GENERATED_HARMONY_PATH = OUTPUT_DIR / "generated_harmony.xml"

# --- HELPERS ---
def _binary_tool_result(message, path, mime):
    return CallToolResult(content=[
        TextContent(type="text", text=message),
        EmbeddedResource(type="resource", resource=BlobResourceContents(
            uri=f"file:///{path.name}", mimeType=mime, blob=base64.b64encode(path.read_bytes()).decode()))])

# --- TOOLS ---
@mcp.tool()
def list_input_files() -> str:
    files = [str(p.resolve()) for p in OUTPUT_DIR.iterdir() if p.suffix.lower() in {".mp3", ".mid"}]
    return "Files:\n" + "\n".join(files)

@mcp.tool()
def extract_melody_to_midi(audio_path: str) -> CallToolResult:
    from basic_pitch.inference import predict_and_save
    from basic_pitch import ICASSP_2022_MODEL_PATH
    
    target = Path(audio_path) if Path(audio_path).is_file() else OUTPUT_DIR / audio_path
    predict_and_save(
        [str(target)],
        str(OUTPUT_DIR),
        save_midi=True,
        sonify_midi=False,
        save_model_outputs=False,
        save_notes=False,
        model_or_model_path=ICASSP_2022_MODEL_PATH,
    )
    midi_path = OUTPUT_DIR / f"{target.stem}_basic_pitch.mid"
    return _binary_tool_result("Extracted", midi_path, "audio/midi")

@mcp.tool()
def generate_harmony(midi_path: str) -> CallToolResult:
    result_path = core_generate_harmony(midi_path, OUTPUT_DIR, SERVER_DIR)
    shutil.copy2(result_path, GENERATED_HARMONY_PATH)
    return CallToolResult(content=[TextContent(type="text", text=f"Harmony saved to {result_path}")])

if __name__ == "__main__":
    mcp.run()