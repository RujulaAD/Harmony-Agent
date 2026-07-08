import copy
from pathlib import Path
from music21 import stream, note, chord, converter, metadata, clef, meter, key

def _find_melody_part(score):
    parts = list(score.parts)
    if not parts:
        melody_part = stream.Part()
        for element in score.flatten().notesAndRests:
            melody_part.insert(element.offset, element)
    else:
        def average_pitch(part):
            pitches = [n.pitch.ps for n in part.flatten().notes if hasattr(n, "pitch")]
            return sum(pitches) / len(pitches) if pitches else float("-inf")
        melody_part = max(parts, key=average_pitch)

    quantized_part = stream.Part()
    for element in melody_part.flatten().notesAndRests:
        snapped_offset = round(element.offset * 4) / 4.0
        snapped_duration = max(0.25, round(element.quarterLength * 4) / 4.0)
        if isinstance(element, note.Note):
            clean_note = note.Note(element.pitch, quarterLength=snapped_duration)
            quantized_part.insert(snapped_offset, clean_note)
        elif isinstance(element, chord.Chord):
            top_pitch = max(element.pitches, key=lambda p: p.ps)
            clean_note = note.Note(top_pitch, quarterLength=snapped_duration)
            quantized_part.insert(snapped_offset, clean_note)
        elif isinstance(element, note.Rest):
            clean_rest = note.Rest(quarterLength=snapped_duration)
            quantized_part.insert(snapped_offset, clean_rest)
    return quantized_part

def _melody_pitch(note_like):
    if isinstance(note_like, note.Note): return note_like.pitch
    if isinstance(note_like, chord.Chord): return max(note_like.pitches, key=lambda p: p.ps)
    return None

def _triad_below(melody_note, active_key=None):
    top_pitch = _melody_pitch(melody_note)
    if top_pitch is None: return [note.Rest(quarterLength=melody_note.quarterLength)]
    if active_key is not None:
        degree = active_key.getScaleDegreeFromPitch(top_pitch)
        if degree in (1, 3, 5): root_degree = 1
        elif degree in (2, 7): root_degree = 5
        elif degree in (4, 6): root_degree = 4
        else: root_degree = 1
        root_pitch = active_key.pitchFromDegree(root_degree)
        while root_pitch.ps > 48: root_pitch = root_pitch.transpose(-12)
        fifth_pitch = root_pitch.transpose(7)
        third_degree = (root_degree + 2) % 7 or 7
        third_pitch = active_key.pitchFromDegree(third_degree)
        while third_pitch.ps <= fifth_pitch.ps: third_pitch = third_pitch.transpose(12)
    else:
        root_pitch = top_pitch.transpose(-12)
        fifth_pitch = root_pitch.transpose(-5)
        third_pitch = root_pitch.transpose(4)
    return [root_pitch, fifth_pitch, third_pitch]

def _build_melody_and_harmony_parts(melody_part, active_key=None):
    raw_notes = list(melody_part.flatten().getElementsByClass(['Note', 'Chord']))
    if not raw_notes: return stream.Part(), stream.Part(), stream.Part()
    
    cleaned_notes = []
    for el in raw_notes:
        pitch_val = _melody_pitch(el)
        if pitch_val and pitch_val.ps >= 43:
            clean_note = note.Note(pitch_val, quarterLength=el.quarterLength)
            clean_note.offset = el.offset
            cleaned_notes.append(clean_note)
    cleaned_notes.sort(key=lambda n: n.offset)
    
    all_notes = []
    for n in cleaned_notes:
        if not all_notes: all_notes.append(n)
        else:
            prev_n = all_notes[-1]
            if abs(n.offset - prev_n.offset) < 0.05:
                if n.pitch.ps > prev_n.pitch.ps: all_notes[-1] = n
            else: all_notes.append(n)

    melody_out = stream.Part(id="Melody")
    bass_out = stream.Part(id="Bass_Pulse")
    pad_out = stream.Part(id="Harmony_Pad")
    
    first_note_offset = float(all_notes[0].offset)
    start_trim = first_note_offset - (first_note_offset % 4.0)
    
    for el in all_notes:
        shifted_offset = el.offset - start_trim
        melody_out.insert(shifted_offset, copy.deepcopy(el))
        
    for current_beat in range(0, int(melody_out.highestTime) + 2, 2):
        window_notes = melody_out.getElementsByOffset(current_beat, current_beat + 2).getElementsByClass('Note')
        if not window_notes: continue
        target_note = max(list(window_notes), key=lambda n: n.quarterLength)
        root, fifth, third = _triad_below(target_note, active_key)
        bass_out.insert(current_beat, note.Note(root, quarterLength=1.0))
        bass_out.insert(current_beat + 1.0, note.Note(root, quarterLength=1.0))
        pad_chord = chord.Chord([third, fifth.transpose(12)])
        pad_chord.quarterLength = 2.0
        pad_out.insert(current_beat, pad_chord)
    return melody_out, bass_out, pad_out

def _trim_empty_measures(score):
    score_with_measures = score.makeMeasures()
    ref_part = score_with_measures.parts[0]
    measures = list(ref_part.getElementsByClass('Measure'))
    if not measures: return score_with_measures
    start_idx, end_idx = 0, len(measures) - 1
    for i, m in enumerate(measures):
        if m.flatten().notes: start_idx = i; break
    for i in range(len(measures)-1, -1, -1):
        if measures[i].flatten().notes: end_idx = i; break
    trimmed_score = stream.Score()
    if score_with_measures.metadata is not None:
        trimmed_score.insert(0, score_with_measures.metadata)
    for part in score_with_measures.parts:
        new_part = stream.Part(id=part.id)
        for i in range(start_idx, end_idx + 1):
            m = copy.deepcopy(part.getElementsByClass('Measure')[i])
            m.number = (i - start_idx) + 1
            new_part.append(m)
        trimmed_score.append(new_part)
    return trimmed_score

def core_generate_harmony(midi_path: str, output_dir: Path, server_dir: Path):
    target = Path(midi_path)
    if not target.is_file(): target = output_dir / midi_path
    xml_output_path = output_dir / f"{target.stem}_harmony.xml"
    midi_score = converter.parse(str(target))
    try: active_key = midi_score.analyze('key')
    except: active_key = None
    m, b, p = _build_melody_and_harmony_parts(_find_melody_part(midi_score), active_key)
    combined = stream.Score()
    combined.append([m, b, p])
    combined = _trim_empty_measures(combined)
    combined.write("musicxml", fp=str(xml_output_path))
    return xml_output_path