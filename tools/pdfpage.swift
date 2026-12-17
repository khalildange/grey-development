// Render one page of a PDF, or part of one, to a JPEG at a given pixel width.
//   pdfpage <in.pdf> <page (1-based)> <width px> <out.jpg> [quality 0-1] [x0,y0,x1,y1] [trim]
// The region is in fractions of the page from its top left; width is the width of the result.
// "trim" then tightens the region to the drawing inside it, leaving a small even margin.
// Uses the trim box, so a print file with bleed renders at its finished size.
// Build: swiftc -O tools/pdfpage.swift -o /tmp/pdfpage
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let a = CommandLine.arguments
guard a.count >= 5, let pageNo = Int(a[2]), let width = Int(a[3]),
      let doc = CGPDFDocument(URL(fileURLWithPath: a[1]) as CFURL),
      let page = doc.page(at: pageNo) else { FileHandle.standardError.write("usage/pdf error\n".data(using: .utf8)!); exit(1) }
let quality = a.count > 5 ? Double(a[5]) ?? 0.82 : 0.82
let box = page.getBoxRect(.trimBox)
var region = CGRect(x: 0, y: 0, width: 1, height: 1)
if a.count > 6 {
    let p = a[6].split(separator: ",").compactMap { Double($0) }
    guard p.count == 4, p[2] > p[0], p[3] > p[1] else { exit(5) }
    region = CGRect(x: p[0], y: p[1], width: p[2] - p[0], height: p[3] - p[1])
}

func draw(_ r: CGRect, _ w: Int) -> CGContext? {
    let scale = CGFloat(w) / (box.width * r.width)
    let h = Int((box.height * r.height * scale).rounded())
    guard let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpace(name: CGColorSpace.sRGB)!,
                              bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return nil }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
    ctx.interpolationQuality = .high
    ctx.scaleBy(x: scale, y: scale)
    // PDF space runs up from the bottom left; the region is measured down from the top left.
    ctx.translateBy(x: -box.minX - r.minX * box.width, y: -box.minY - (1 - r.maxY) * box.height)
    ctx.drawPDFPage(page)
    return ctx
}

if a.count > 7, a[7] == "trim", let c = draw(region, 900), let data = c.data {
    let px = data.bindMemory(to: UInt8.self, capacity: c.bytesPerRow * c.height)
    let at = { (x: Int, y: Int) -> [Int] in let i = y * c.bytesPerRow + x * 4; return [Int(px[i]), Int(px[i + 1]), Int(px[i + 2])] }
    let bg = at(2, 2)
    var x0 = c.width, x1 = 0, y0 = c.height, y1 = 0
    for y in 0..<c.height { for x in 0..<c.width {
        let p = at(x, y)
        if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > 60 { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) }
    } }
    if x1 > x0, y1 > y0 {
        let m = 14.0, sx = region.width / Double(c.width), sy = region.height / Double(c.height)
        let nx0 = region.minX + max(0, Double(x0) - m) * sx, nx1 = region.minX + min(Double(c.width), Double(x1) + m) * sx
        let ny0 = region.minY + max(0, Double(y0) - m) * sy, ny1 = region.minY + min(Double(c.height), Double(y1) + m) * sy
        region = CGRect(x: nx0, y: ny0, width: nx1 - nx0, height: ny1 - ny0)
    }
}
guard let img = draw(region, width)?.makeImage(),
      let dst = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[4]) as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else { exit(3) }
CGImageDestinationAddImage(dst, img, [kCGImageDestinationLossyCompressionQuality: quality] as CFDictionary)
exit(CGImageDestinationFinalize(dst) ? 0 : 4)
