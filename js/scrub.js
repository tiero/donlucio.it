/* Decode an H.264 MP4 once and draw frames on a canvas.
   ScrubFilm.load(urls) fetches and decodes each clip in order.
   ScrubFilm.draw(ctx, frameIndex, rect) paints one cached frame.
   Do not drive the film by setting video.currentTime. */

(function (global) {
  const FRAME_QUALITY = 0.82;
  const BITMAP_CACHE = 28;

  function u32(view, offset) {
    return view.getUint32(offset);
  }

  function readBoxes(buffer, start, end) {
    const view = new DataView(buffer);
    const boxes = [];
    let offset = start;
    while (offset + 8 <= end) {
      let size = u32(view, offset);
      const type = String.fromCharCode(
        view.getUint8(offset + 4),
        view.getUint8(offset + 5),
        view.getUint8(offset + 6),
        view.getUint8(offset + 7)
      );
      let header = 8;
      if (size === 1) {
        if (offset + 16 > end) break;
        size = Number(view.getBigUint64(offset + 8));
        header = 16;
      } else if (size === 0) {
        size = end - offset;
      }
      if (size < header || offset + size > end) break;
      boxes.push({ type, start: offset, header, size, end: offset + size });
      offset += size;
    }
    return boxes;
  }

  function findBox(buffer, start, end, path) {
    const boxes = readBoxes(buffer, start, end);
    const head = path[0];
    for (const box of boxes) {
      if (box.type !== head) continue;
      if (path.length === 1) return box;
      const nested = findBox(buffer, box.start + box.header, box.end, path.slice(1));
      if (nested) return nested;
    }
    return null;
  }

  function findBoxes(buffer, start, end, type) {
    return readBoxes(buffer, start, end).filter((box) => box.type === type);
  }

  function parseMdhd(buffer, box) {
    const view = new DataView(buffer);
    const version = view.getUint8(box.start + box.header);
    if (version === 1) {
      return { timescale: u32(view, box.start + box.header + 20) };
    }
    return { timescale: u32(view, box.start + box.header + 12) };
  }

  function parseStts(buffer, box) {
    const view = new DataView(buffer);
    let offset = box.start + box.header + 4;
    const count = u32(view, offset);
    offset += 4;
    const entries = [];
    for (let i = 0; i < count; i += 1) {
      entries.push({ count: u32(view, offset), delta: u32(view, offset + 4) });
      offset += 8;
    }
    return entries;
  }

  function parseCtts(buffer, box) {
    if (!box) return null;
    const view = new DataView(buffer);
    const version = view.getUint8(box.start + box.header);
    let offset = box.start + box.header + 4;
    const count = u32(view, offset);
    offset += 4;
    const entries = [];
    for (let i = 0; i < count; i += 1) {
      const sampleCount = u32(view, offset);
      const sampleOffset = version === 1 ? view.getInt32(offset + 4) : u32(view, offset + 4);
      entries.push({ count: sampleCount, offset: sampleOffset });
      offset += 8;
    }
    return entries;
  }

  function expandRuns(entries, total, fallback) {
    const values = [];
    if (!entries) {
      for (let i = 0; i < total; i += 1) values.push(fallback);
      return values;
    }
    for (const entry of entries) {
      for (let i = 0; i < entry.count; i += 1) values.push(entry.delta ?? entry.offset);
    }
    while (values.length < total) values.push(fallback);
    return values.slice(0, total);
  }

  function parseStsz(buffer, box) {
    const view = new DataView(buffer);
    const uniform = u32(view, box.start + box.header + 4);
    const count = u32(view, box.start + box.header + 8);
    const sizes = [];
    if (uniform) {
      for (let i = 0; i < count; i += 1) sizes.push(uniform);
      return sizes;
    }
    let offset = box.start + box.header + 12;
    for (let i = 0; i < count; i += 1) {
      sizes.push(u32(view, offset));
      offset += 4;
    }
    return sizes;
  }

  function parseStsc(buffer, box) {
    const view = new DataView(buffer);
    let offset = box.start + box.header + 4;
    const count = u32(view, offset);
    offset += 4;
    const entries = [];
    for (let i = 0; i < count; i += 1) {
      entries.push({
        firstChunk: u32(view, offset),
        samplesPerChunk: u32(view, offset + 4),
      });
      offset += 12;
    }
    return entries;
  }

  function parseChunkOffsets(buffer, stco, co64) {
    const view = new DataView(buffer);
    const box = co64 || stco;
    let offset = box.start + box.header + 4;
    const count = u32(view, offset);
    offset += 4;
    const offsets = [];
    for (let i = 0; i < count; i += 1) {
      if (co64) {
        offsets.push(Number(view.getBigUint64(offset)));
        offset += 8;
      } else {
        offsets.push(u32(view, offset));
        offset += 4;
      }
    }
    return offsets;
  }

  function parseStss(buffer, box, sampleCount) {
    const keys = new Set();
    if (!box) {
      keys.add(0);
      return keys;
    }
    const view = new DataView(buffer);
    let offset = box.start + box.header + 4;
    const count = u32(view, offset);
    offset += 4;
    for (let i = 0; i < count; i += 1) {
      keys.add(u32(view, offset) - 1);
      offset += 4;
    }
    if (!keys.size) keys.add(0);
    if (sampleCount < 1) keys.add(0);
    return keys;
  }

  function parseAvcC(buffer, stsd) {
    const view = new DataView(buffer);
    // stsd: version/flags + entry count, then sample entries
    let offset = stsd.start + stsd.header + 8;
    const entrySize = u32(view, offset);
    const entryType = String.fromCharCode(
      view.getUint8(offset + 4),
      view.getUint8(offset + 5),
      view.getUint8(offset + 6),
      view.getUint8(offset + 7)
    );
    if (entryType !== "avc1" && entryType !== "avc3") {
      throw new Error("unsupported sample entry " + entryType);
    }
    const entryEnd = offset + entrySize;
    // VisualSampleEntry is 86 bytes after the box header
    const children = readBoxes(buffer, offset + 86, entryEnd);
    const avcC = children.find((box) => box.type === "avcC");
    if (!avcC) throw new Error("missing avcC");
    const description = new Uint8Array(buffer, avcC.start + avcC.header, avcC.size - avcC.header);
    const profile = description[1].toString(16).padStart(2, "0");
    const compat = description[2].toString(16).padStart(2, "0");
    const level = description[3].toString(16).padStart(2, "0");
    const width = view.getUint16(offset + 32);
    const height = view.getUint16(offset + 34);
    return {
      codec: "avc1." + profile + compat + level,
      description,
      width,
      height,
    };
  }

  function sampleOffsets(sizes, stsc, chunkOffsets) {
    const offsets = [];
    let sample = 0;
    for (let chunk = 0; chunk < chunkOffsets.length; chunk += 1) {
      let samplesPerChunk = stsc[stsc.length - 1].samplesPerChunk;
      for (let i = 0; i < stsc.length; i += 1) {
        const next = stsc[i + 1];
        if (!next || chunk + 1 < next.firstChunk) {
          samplesPerChunk = stsc[i].samplesPerChunk;
          break;
        }
      }
      let cursor = chunkOffsets[chunk];
      for (let i = 0; i < samplesPerChunk; i += 1) {
        offsets.push(cursor);
        cursor += sizes[sample];
        sample += 1;
      }
    }
    return offsets;
  }

  function demuxMp4(buffer) {
    const moov = findBox(buffer, 0, buffer.byteLength, ["moov"]);
    if (!moov) throw new Error("missing moov");
    const traks = findBoxes(buffer, moov.start + moov.header, moov.end, "trak");
    let video = null;
    for (const trak of traks) {
      const hdlr = findBox(buffer, trak.start + trak.header, trak.end, ["mdia", "hdlr"]);
      if (!hdlr) continue;
      const view = new DataView(buffer);
      const handler = String.fromCharCode(
        view.getUint8(hdlr.start + hdlr.header + 8),
        view.getUint8(hdlr.start + hdlr.header + 9),
        view.getUint8(hdlr.start + hdlr.header + 10),
        view.getUint8(hdlr.start + hdlr.header + 11)
      );
      if (handler === "vide") {
        video = trak;
        break;
      }
    }
    if (!video) throw new Error("missing video track");
    const mdiaStart = findBox(buffer, video.start + video.header, video.end, ["mdia"]);
    const mdhd = findBox(buffer, mdiaStart.start + mdiaStart.header, mdiaStart.end, ["mdhd"]);
    const stbl = findBox(buffer, video.start + video.header, video.end, ["mdia", "minf", "stbl"]);
    const stsd = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stsd"]);
    const stts = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stts"]);
    const ctts = findBox(buffer, stbl.start + stbl.header, stbl.end, ["ctts"]);
    const stsc = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stsc"]);
    const stsz = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stsz"]);
    const stco = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stco"]);
    const co64 = findBox(buffer, stbl.start + stbl.header, stbl.end, ["co64"]);
    const stss = findBox(buffer, stbl.start + stbl.header, stbl.end, ["stss"]);
    const config = parseAvcC(buffer, stsd);
    const sizes = parseStsz(buffer, stsz);
    const offsets = sampleOffsets(sizes, parseStsc(buffer, stsc), parseChunkOffsets(buffer, stco, co64));
    const deltas = expandRuns(parseStts(buffer, stts), sizes.length, 1);
    const composition = expandRuns(parseCtts(buffer, ctts), sizes.length, 0);
    const keys = parseStss(buffer, stss, sizes.length);
    const timescale = parseMdhd(buffer, mdhd).timescale || 24;
    let decodeTime = 0;
    const samples = sizes.map((size, index) => {
      const dts = decodeTime;
      decodeTime += deltas[index];
      return {
        offset: offsets[index],
        size,
        timestamp: Math.round(((dts + composition[index]) * 1e6) / timescale),
        duration: Math.round((deltas[index] * 1e6) / timescale),
        key: keys.has(index),
      };
    });
    return { config, samples, timescale };
  }

  async function blobFromFrame(frame) {
    const width = frame.displayWidth || frame.codedWidth;
    const height = frame.displayHeight || frame.codedHeight;
    const canvas = typeof OffscreenCanvas === "function"
      ? new OffscreenCanvas(width, height)
      : Object.assign(document.createElement("canvas"), { width, height });
    const ctx = canvas.getContext("2d", { alpha: false });
    ctx.drawImage(frame, 0, 0, width, height);
    frame.close();
    if (canvas.convertToBlob) {
      return canvas.convertToBlob({ type: "image/jpeg", quality: FRAME_QUALITY });
    }
    return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", FRAME_QUALITY));
  }

  async function decodeClip(buffer) {
    if (typeof VideoDecoder !== "function") throw new Error("WebCodecs unavailable");
    const { config, samples } = demuxMp4(buffer);
    const support = await VideoDecoder.isConfigSupported({
      codec: config.codec,
      description: config.description,
      codedWidth: config.width,
      codedHeight: config.height,
    });
    if (!support.supported) throw new Error("codec unsupported " + config.codec);

    const decoded = [];
    let decoderError = null;
    const decoder = new VideoDecoder({
      output(frame) {
        decoded.push(frame);
      },
      error(error) {
        decoderError = error;
      },
    });
    decoder.configure({
      codec: config.codec,
      description: config.description,
      codedWidth: config.width,
      codedHeight: config.height,
    });

    for (const sample of samples) {
      if (decoderError) throw decoderError;
      decoder.decode(
        new EncodedVideoChunk({
          type: sample.key ? "key" : "delta",
          timestamp: sample.timestamp,
          duration: sample.duration,
          data: new Uint8Array(buffer, sample.offset, sample.size),
        })
      );
    }
    await decoder.flush();
    decoder.close();
    if (decoderError) throw decoderError;
    decoded.sort((a, b) => a.timestamp - b.timestamp);
    const blobs = [];
    for (const frame of decoded) blobs.push(await blobFromFrame(frame));
    return { blobs, width: config.width, height: config.height };
  }

  class ScrubFilm {
    constructor() {
      this.frames = [];
      this.width = 1280;
      this.height = 720;
      this.readyCount = 0;
      this.bitmaps = new Map();
      this.pending = new Map();
      this.lastBitmap = null;
      this.lastIndex = 0;
    }

    get length() {
      return this.frames.length;
    }

    async load(urls, onClip) {
      for (let i = 0; i < urls.length; i += 1) {
        const response = await fetch(urls[i]);
        if (!response.ok) throw new Error("failed to fetch " + urls[i]);
        const buffer = await response.arrayBuffer();
        const clip = await decodeClip(buffer);
        this.width = clip.width;
        this.height = clip.height;
        this.frames.push(...clip.blobs);
        this.readyCount = this.frames.length;
        if (onClip) onClip(i, this.readyCount);
      }
      return this.readyCount;
    }

    async bitmap(index) {
      const clamped = Math.max(0, Math.min(this.frames.length - 1, index));
      if (this.bitmaps.has(clamped)) return this.bitmaps.get(clamped);
      if (this.pending.has(clamped)) return this.pending.get(clamped);
      const task = createImageBitmap(this.frames[clamped]).then((bitmap) => {
        this.pending.delete(clamped);
        this.bitmaps.set(clamped, bitmap);
        this.trim(clamped);
        return bitmap;
      });
      this.pending.set(clamped, task);
      return task;
    }

    trim(center) {
      if (this.bitmaps.size <= BITMAP_CACHE) return;
      const keys = [...this.bitmaps.keys()].sort((a, b) => Math.abs(b - center) - Math.abs(a - center));
      while (this.bitmaps.size > BITMAP_CACHE && keys.length) {
        const key = keys.shift();
        const bitmap = this.bitmaps.get(key);
        if (bitmap === this.lastBitmap) continue;
        this.bitmaps.delete(key);
        bitmap?.close?.();
      }
    }

    prefetch(index) {
      if (!this.frames.length) return;
      const start = Math.max(0, index - 8);
      const end = Math.min(this.frames.length - 1, index + 10);
      for (let i = start; i <= end; i += 1) this.bitmap(i);
    }

    draw(ctx, index, dest) {
      if (!this.frames.length) return false;
      const clamped = Math.max(0, Math.min(this.frames.length - 1, Math.round(index)));
      this.prefetch(clamped);
      let bitmap = this.bitmaps.get(clamped) || this.lastBitmap;
      if (!bitmap) {
        this.bitmap(clamped).then((ready) => {
          this.lastBitmap = ready;
          this.lastIndex = clamped;
        });
        return false;
      }
      try {
        ctx.drawImage(bitmap, dest.x, dest.y, dest.w, dest.h);
      } catch (error) {
        this.lastBitmap = null;
        this.bitmaps.delete(clamped);
        this.bitmap(clamped);
        return false;
      }
      if (this.bitmaps.has(clamped)) {
        this.lastBitmap = bitmap;
        this.lastIndex = clamped;
      }
      return true;
    }

    currentBitmap() {
      return this.bitmaps.get(this.lastIndex) || this.lastBitmap;
    }
  }

  global.ScrubFilm = ScrubFilm;
  global.demuxMp4 = demuxMp4;
})(window);
