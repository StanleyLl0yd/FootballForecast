export function parseRgb(value) {
  const match=String(value).match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/i);
  if(!match)throw new Error(`expected rgb color, got ${value}`);
  return {r:+match[1],g:+match[2],b:+match[3],a:match[4]===undefined?1:+match[4]};
}

export function parseColor(value) {
  const text=String(value).trim();
  const hex=text.match(/#([0-9a-f]{6})\b/i);
  if(hex){
    const n=hex[1];
    return {r:parseInt(n.slice(0,2),16),g:parseInt(n.slice(2,4),16),b:parseInt(n.slice(4,6),16),a:1};
  }
  return parseRgb(text);
}

export function luminance(rgb) {
  const color=typeof rgb==='string'?parseColor(rgb):rgb;
  const channels=[color.r,color.g,color.b].map(value=>value/255)
    .map(value=>value<=.04045?value/12.92:((value+.055)/1.055)**2.4);
  return .2126*channels[0]+.7152*channels[1]+.0722*channels[2];
}

export function contrastRatio(foreground,background) {
  const a=luminance(foreground),b=luminance(background);
  return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
}
