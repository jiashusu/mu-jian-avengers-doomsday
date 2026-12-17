import CoreImage
import Foundation
import AVFoundation
import Vision

let args = CommandLine.arguments
let asset = AVURLAsset(url:URL(fileURLWithPath:args[1]))
let reader = try AVAssetReader(asset:asset)
let track = asset.tracks(withMediaType:.video)[0]
let out = AVAssetReaderTrackOutput(track:track,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange])
out.alwaysCopiesSampleData=false
reader.add(out)
let start = Double(args[2])!, end = Double(args[3])!
reader.timeRange=CMTimeRange(start:CMTime(seconds:start,preferredTimescale:60000),end:CMTime(seconds:end,preferredTimescale:60000))
guard reader.startReading() else {throw reader.error!}
let ci=CIContext()
var previous=[UInt64](), lastOCR = -10.0, lastCheck = -10.0, lastTime=start
var history=[(Double,Int)]()
var lastText="", count=0
let req=VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.recognitionLanguages=["zh-Hans","zh-Hant","en-US"]
req.usesLanguageCorrection=true
let top=Double(args[4])!, bottom=Double(args[5])!
func scan(_ sample: CMSampleBuffer) throws {
 let t=sample.presentationTimeStamp.seconds
 guard let buf=sample.imageBuffer else{return}
 let w=CVPixelBufferGetWidth(buf), h=CVPixelBufferGetHeight(buf)
 let y0=max(6,Int(Double(h)*top)), y1=min(h-6,Int(Double(h)*bottom))
 let step=max(1,w/800), d=max(3,w/350)
 CVPixelBufferLockBaseAddress(buf,.readOnly)
 let row=CVPixelBufferGetBytesPerRowOfPlane(buf,0)
 let p=CVPixelBufferGetBaseAddressOfPlane(buf,0)!.assumingMemoryBound(to:UInt8.self)
 var bits=[UInt64](), v:UInt64=0, k=0, total=0
 bits.reserveCapacity(3000)
 for y in stride(from:y0,to:y1,by:step){
  let a=p+y*row
  for x in stride(from:w/12,to:w-w/12,by:step){
   let b=Int(a[x])
   if b>143 && (Int(a[x-d])+55<b || Int(a[x+d])+55<b || Int(a[x-row*d])+55<b || Int(a[x+row*d])+55<b){
    v |= 1 << (k & 63)
    total+=1
   }
   k+=1
   if k&63==0 {bits.append(v);v=0}
  }
 }
 bits.append(v)
 CVPixelBufferUnlockBaseAddress(buf,.readOnly)
 var diff=0, overlap=0, old=0
 if previous.count==bits.count{
  for i in bits.indices{
   diff += (bits[i]^previous[i]).nonzeroBitCount
   overlap += (bits[i]&previous[i]).nonzeroBitCount
   old += previous[i].nonzeroBitCount
  }
 }
 history.append((t,diff))
 previous=bits
 lastTime=t
 if t-lastCheck<0.19 {return}
 lastCheck=t
 let edge=history.max{$0.1<$1.1}!
 history.removeAll(keepingCapacity:true)
 var result=""
 if total>38 {
  if edge.1 < max(30,total/3) && t-lastOCR<0.85 {return}
  let crop=CGRect(x:w/15,y:h-y1,width:w-2*(w/15),height:y1-y0)
  let img=ci.createCGImage(CIImage(cvPixelBuffer:buf),from:crop)!
  try VNImageRequestHandler(cgImage:img).perform([req])
  lastOCR=t
  let lines=(req.results ?? []).sorted{a,b in
   abs(a.boundingBox.midY-b.boundingBox.midY)<0.1 ? a.boundingBox.minX<b.boundingBox.minX : a.boundingBox.midY>b.boundingBox.midY
  }
  result=lines.compactMap{$0.topCandidates(1).first?.string}.filter{$0.range(of:"[一-鿿]",options:.regularExpression) != nil}.joined(separator:" ")
 }
 if result != lastText || !result.isEmpty {
  print(edge.0,t,result,separator:"\t")
  lastText=result
 }
 count+=1
 if count%100==0 {fflush(stdout);fputs("\(Int(t))s\n",stderr)}
}
while let s=out.copyNextSampleBuffer(){try autoreleasepool{try scan(s)}}
if reader.status == .failed {throw reader.error!}
print(min(end,lastTime+track.minFrameDuration.seconds),end,"",separator:"\t")
