/**
 * Employee photo in any format the browser can read (JPG, PNG, WebP, GIF, BMP, AVIF, ICO, SVG…)
 * becomes one JPEG, at most 1200 px on its longer side (owner, 2026-12-11: "other formats bhi
 * upload ho and set ho"). Every screen and the mobile app then show the same file type.
 */
const MAX_SIDE = 1200
const HEIC = /\.(heic|heif)$/i
const IMAGE_EXT = /\.(jpe?g|jfif|png|webp|gif|bmp|avif|ico|svg|tiff?)$/i

export class PhotoFormatError extends Error {}

export function looksLikeImage(file: File): boolean {
  return file.type.startsWith('image/') || IMAGE_EXT.test(file.name) || HEIC.test(file.name)
}

function decode(file: File): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const img = new Image()
    img.onload = () => { URL.revokeObjectURL(url); resolve(img) }
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('decode')) }
    img.src = url
  })
}

export async function photoToJpeg(file: File): Promise<File> {
  let img: HTMLImageElement
  try {
    img = await decode(file)
  } catch {
    if (HEIC.test(file.name) || /heic|heif/i.test(file.type)) {
      throw new PhotoFormatError(`'${file.name}' is an iPhone HEIC photo, which this browser can't read. On the iPhone, share the photo as JPG `
        + '(or set Settings › Camera › Formats › Most Compatible) and upload that, or take a screenshot of it and upload the screenshot.')
    }
    throw new PhotoFormatError(`'${file.name}' can't be read as a picture by this browser. Save it as JPG or PNG and upload that.`)
  }
  const w = img.naturalWidth || img.width || MAX_SIDE
  const h = img.naturalHeight || img.height || MAX_SIDE
  const scale = Math.min(1, MAX_SIDE / Math.max(w, h))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(w * scale))
  canvas.height = Math.max(1, Math.round(h * scale))
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new PhotoFormatError('This browser could not prepare the photo. Try again, or use another browser.')
  ctx.fillStyle = '#ffffff'  // transparent PNG / GIF backgrounds become white, not black
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
  const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.9))
  if (!blob) throw new PhotoFormatError('This browser could not convert the photo to JPG. Save it as JPG and upload that.')
  const base = file.name.replace(/\.[^.]+$/, '') || 'photo'
  return new File([blob], `${base}.jpg`, { type: 'image/jpeg' })
}
