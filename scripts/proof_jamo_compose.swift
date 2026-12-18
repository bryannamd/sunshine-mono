// CoreText check for issue #1: every NFD modern syllable must shape to the
// same single glyph and advance as its NFC form, without font fallback.
import Foundation
import CoreText
let root=URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let dir=CommandLine.arguments.count>1 ? CommandLine.arguments[1] : "fonts/jamo-compose"
func glyphs(_ s:String,_ font:CTFont,_ name:String)->([CGGlyph],Double) {
 let line=CTLineCreateWithAttributedString(NSAttributedString(string:s,attributes:[NSAttributedString.Key(kCTFontAttributeName as String):font]))
 var out:[CGGlyph]=[]
 for run in CTLineGetGlyphRuns(line) as! [CTRun] {
  let used=(CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
  precondition(CTFontCopyPostScriptName(used) as String==name,"fallback for \(s)")
  var g=[CGGlyph](repeating:0,count:CTRunGetGlyphCount(run))
  CTRunGetGlyphs(run,CFRange(location:0,length:0),&g);out+=g
 }
 return (out,CTLineGetTypographicBounds(line,nil,nil,nil))
}
var results:[[String:Any]]=[]
var exitCode:Int32=0
for style in ["Regular","Bold"] {
 let path=dir.hasPrefix("fonts/releases") ? "\(dir)/SunshineMono-\(style).ttf" : "\(dir)/MMCodingB3-\(style).ttf"
 let cg=CGFont(CGDataProvider(url:root.appendingPathComponent(path) as CFURL)!)!
 let name=cg.postScriptName! as String
 let font=CTFontCreateWithGraphicsFont(cg,16,nil,nil)
 var composed=0,partialComposed=0,failed:[String]=[]
 for cp in 0xAC00...0xD7A3 {
  let nfc=String(UnicodeScalar(cp)!);let nfd=nfc.decomposedStringWithCanonicalMapping
  let (a,wa)=glyphs(nfc,font,name),(b,wb)=glyphs(nfd,font,name)
  if a.count==1 && a==b && abs(wa-wb)<0.001 {composed+=1} else {failed.append(nfc)}
  // LV syllable + trailing jamo is canonically equivalent to the LVT syllable.
  let t=(cp-0xAC00)%28
  if t>0 {
   let partial=String(UnicodeScalar(cp-t)!)+String(UnicodeScalar(0x11A7+t)!)
   let (c,wc)=glyphs(partial,font,name)
   if a==c && abs(wa-wc)<0.001 {partialComposed+=1} else {failed.append(partial)}
  }
 }
 // Hangul text must not change Fira ligatures that follow it (compare to 0.5.1).
 let base=CTFontCreateWithGraphicsFont(CGFont(CGDataProvider(url:root.appendingPathComponent("fonts/releases/0.5.1/SunshineMono-\(style).ttf") as CFURL)!)!,16,nil,nil)
 let code=["// 한글 -> 값 != 0 === 1 <= 2 >= 3 :: www","값 => {x |> y} && z || 읽기 /* 주석 */"]
 let ligaturesKept=code.allSatisfy{c in glyphs(c,font,name).0==glyphs(c,base,CTFontCopyPostScriptName(base) as String).0}
 let sample="스크린샷 2026-12-18 (1).png"
 let (s1,w1)=glyphs(sample,font,name),(s2,w2)=glyphs(sample.decomposedStringWithCanonicalMapping,font,name)
 results.append(["style":style,"font":path,"composed":composed,"partial_lv_t_composed":partialComposed,"failed_count":failed.count,"failed_sample":Array(failed.prefix(20)),"filename_sample_identical":s1==s2 && abs(w1-w2)<0.001,"ligatures_after_hangul_same_as_0_5_1":ligaturesKept])
 print(style,path,"composed",composed,"/ 11172; LV+T",partialComposed,"/ 10773; failed",failed.count,"; file name sample identical",s1==s2,"; ligatures after Hangul same as 0.5.1",ligaturesKept)
 if composed != 11172 || partialComposed != 10773 || s1 != s2 || !ligaturesKept {exitCode=1}
}
if dir=="fonts/jamo-compose" {
 try JSONSerialization.data(withJSONObject:results,options:[.prettyPrinted,.sortedKeys]).write(to:root.appendingPathComponent("docs/jamo-compose-coretext-verification.json"))
}
exit(exitCode)
