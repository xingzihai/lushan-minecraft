package org.lushan.quarters;

import java.util.Arrays;
/** Quarter-grid arithmetic shared by client highlighting and authoritative editing. */
public final class GridOps {
 public static int index(int x,int y,int z){return x|(z<<2)|(y<<4);}
 public static int x(int i){return i&3;}
 public static int y(int i){return i>>4;}
 public static int z(int i){return (i>>2)&3;}
 public static int pick(double local,int normal){
  // Select material just inside the surface, even with negative coordinates.
  return Math.max(0,Math.min(3,(int)Math.floor(local*4-normal*.0001)));
 }
 public static int offset(int i,int dx,int dy,int dz){
  return index((x(i)+dx)&3,(y(i)+dy)&3,(z(i)+dz)&3);
 }
 public static byte[] rotated(byte[] src,boolean reverse){
  var result=new byte[64];
  for(int i=0;i<64;i++){
   int j=index(3-z(i),y(i),x(i));
   if(reverse)result[i]=src[j];else result[j]=src[i];
  }
  return result;
 }
 public static byte[] changed(byte[] src,int target,int value,boolean paintAll,int plane) {
  byte[] r=src.clone();
  if(plane>=0){
   for(int j=0;j<64;j++)
    if(r[j]==0 && ((target^j)&plane)==0)r[j]=(byte)value;
  }else if(paintAll){
   for(int j=0;j<64;j++)if(src[j]==src[target])r[j]=(byte)value;
  }else r[target]=(byte)value;
  return r;
 }
 static boolean empty(byte[] a){
  for(byte b:a)if(b!=0)return false;
  return true;
 }
}
