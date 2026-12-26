/* Load a WebP frame sequence and draw frames on a canvas.
   ScrubFilm.load(root, mobile) fetches frames with plain Image().
   ScrubFilm.draw(ctx, frameIndex, rect) paints the nearest loaded frame.
   Do not decode MP4s in the browser and do not drive a video with currentTime. */

(function (global) {
  const FRAME_COUNT = 90;

  function pad(index) {
    return String(index + 1).padStart(3, "0");
  }

  function loadImage(url) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.decoding = "async";
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("failed to load " + url));
      image.src = url;
    });
  }

  class ScrubFilm {
    constructor() {
      this.images = new Array(FRAME_COUNT);
      this.loaded = new Array(FRAME_COUNT).fill(false);
      this.width = 1280;
      this.height = 720;
      this.readyCount = 0;
      this.lastImage = null;
      this.lastIndex = 0;
      this.pending = new Map();
    }

    get length() {
      return this.readyCount;
    }

    url(root, folder, index) {
      return root + folder + "/" + pad(index) + ".webp";
    }

    async loadOne(root, folder, index) {
      if (this.loaded[index]) return this.images[index];
      if (this.pending.has(index)) return this.pending.get(index);
      const task = loadImage(this.url(root, folder, index)).then((image) => {
        this.pending.delete(index);
        if (this.loaded[index]) return this.images[index];
        this.images[index] = image;
        this.loaded[index] = true;
        this.readyCount += 1;
        if (image.naturalWidth) {
          this.width = image.naturalWidth;
          this.height = image.naturalHeight;
        }
        this.lastImage = this.lastImage || image;
        return image;
      }).catch((error) => {
        this.pending.delete(index);
        throw error;
      });
      this.pending.set(index, task);
      return task;
    }

    async loadBatch(root, folder, indexes) {
      const jobs = indexes.map((index) =>
        this.loadOne(root, folder, index).catch((error) => {
          console.error(error);
          return null;
        })
      );
      await Promise.all(jobs);
    }

    async load(root, mobile, onFirst) {
      this.root = root;
      this.folder = mobile ? "frames-m" : "frames-d";
      await this.loadOne(root, this.folder, 0);
      if (onFirst) onFirst(this.images[0]);

      const keys = [];
      for (let i = 5; i < FRAME_COUNT; i += 5) keys.push(i);
      if (keys[keys.length - 1] !== FRAME_COUNT - 1) keys.push(FRAME_COUNT - 1);
      for (let i = 0; i < keys.length; i += 6) {
        await this.loadBatch(root, this.folder, keys.slice(i, i + 6));
      }

      const rest = [];
      for (let i = 1; i < FRAME_COUNT; i += 1) {
        if (!this.loaded[i]) rest.push(i);
      }
      for (let i = 0; i < rest.length; i += 5) {
        await this.loadBatch(root, this.folder, rest.slice(i, i + 5));
      }
      return this.readyCount;
    }

    prefetch(index) {
      if (!this.root || !this.folder) return;
      const center = Math.max(0, Math.min(FRAME_COUNT - 1, Math.round(index)));
      const wanted = [];
      for (let delta = 0; delta <= 6; delta += 1) {
        const before = center - delta;
        const after = center + delta;
        if (before >= 0 && !this.loaded[before]) wanted.push(before);
        if (delta && after < FRAME_COUNT && !this.loaded[after]) wanted.push(after);
        if (wanted.length >= 4) break;
      }
      wanted.slice(0, 4).forEach((frame) => {
        this.loadOne(this.root, this.folder, frame).catch((error) => console.error(error));
      });
    }

    nearest(index) {
      const clamped = Math.max(0, Math.min(FRAME_COUNT - 1, Math.round(index)));
      if (this.loaded[clamped]) return { image: this.images[clamped], index: clamped };
      for (let delta = 1; delta < FRAME_COUNT; delta += 1) {
        const before = clamped - delta;
        const after = clamped + delta;
        if (before >= 0 && this.loaded[before]) return { image: this.images[before], index: before };
        if (after < FRAME_COUNT && this.loaded[after]) return { image: this.images[after], index: after };
      }
      if (this.lastImage) return { image: this.lastImage, index: this.lastIndex };
      return null;
    }

    draw(ctx, index, dest) {
      this.prefetch(index);
      const found = this.nearest(index);
      if (!found) return false;
      ctx.drawImage(found.image, dest.x, dest.y, dest.w, dest.h);
      this.lastImage = found.image;
      this.lastIndex = found.index;
      return true;
    }
  }

  global.ScrubFilm = ScrubFilm;
  global.RISERVA_FRAME_COUNT = FRAME_COUNT;
})(window);
