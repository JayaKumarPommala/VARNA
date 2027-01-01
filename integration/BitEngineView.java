
/**
 * Java BitEngine boundary: a counted six-bit view of an already RC2-validated
 * primary stream. Retain the original VARNA frame separately. Not a validator
 * for a whole container and not a replacement for the existing BitEngine.
 */
public final class BitEngineView {
    private final byte[] packed;
    private final int count;
    public BitEngineView(byte[] packed, int count) {
        if (packed == null || count < 0 || (6L*count+7)/8 != packed.length)
            throw new IllegalArgumentException("count/length");
        // Validate the same privately owned snapshot that get() will read.
        // The caller must not mutate the source concurrently during construction.
        this.packed=packed.clone(); this.count=count;
        int pad=(int)((8-6L*count%8)%8);
        if (pad!=0 && (this.packed[this.packed.length-1] & ((1<<pad)-1))!=0)
            throw new IllegalArgumentException("padding");
        for(int i=0;i<count;i++) {
            int id=get(i);
            if(id==53 || id>=57) throw new IllegalArgumentException("non-semantic ID");
        }
    }
    public int size(){return count;}
    public int get(int i) {
        if(i<0 || i>=count)throw new IndexOutOfBoundsException(i);
        long bit=6L*i; int b=(int)(bit>>>3), shift=(int)(bit&7);
        int word=(packed[b]&255)<<8;
        if(b+1<packed.length)word|=packed[b+1]&255;
        return (word >>> (10-shift)) & 63;
    }
    public boolean member(int i,long rawMask){return ((rawMask >>> get(i))&1L)!=0;}
    private static byte[] pack(int... ids) {
        byte[] bytes=new byte[(6*ids.length+7)/8];
        for(int i=0;i<ids.length;i++) for(int k=0;k<6;k++)
            if((ids[i]&(1<<(5-k)))!=0) {
                int bit=6*i+k; bytes[bit/8]|=(byte)(1<<(7-bit%8));
            }
        return bytes;
    }
    private static void reject(Runnable call, Class<? extends RuntimeException> type) {
        try { call.run(); } catch(RuntimeException error) {
            if(type.isInstance(error))return;
            throw new AssertionError("unexpected exception",error);
        }
        throw new AssertionError("accepted invalid input");
    }
    public static void main(String[] args) {
        int checks=0;
        for(int n=0;n<=64;n++){
            int[] ids=new int[n]; byte[] bytes=new byte[(6*n+7)/8];
            for(int i=0;i<n;i++){
                int id=i%56; if(id>=53)id++;
                ids[i]=id;
                for(int k=0;k<6;k++)if((id&(1<<(5-k)))!=0){
                    int b=6*i+k; bytes[b/8]|=(byte)(1<<(7-b%8));
                }
            }
            BitEngineView v=new BitEngineView(bytes,n);
            if(v.size()!=n)throw new AssertionError();
            for(int i=0;i<n;i++){
                if(v.get(i)!=ids[i])throw new AssertionError();
                for(int k=0;k<64;k++){
                    if(v.member(i,1L<<k)!=(ids[i]==k))throw new AssertionError();
                    checks++;
                }
            }
        }
        System.out.println(checks+" Java packed-view membership checks passed");
        int guards=0;
        for(int offset=0;offset<4;offset++) for(int id=0;id<64;id++) {
            int[] ids=new int[offset+1]; ids[offset]=id;
            final byte[] frame=pack(ids);
            if(id==53 || id>=57) reject(()->new BitEngineView(frame,ids.length),IllegalArgumentException.class);
            else if(new BitEngineView(frame,ids.length).get(offset)!=id)throw new AssertionError();
            guards++;
        }
        for(int n=1;n<=7;n++) {
            final int count=n;
            final byte[] frame=pack(new int[n]);
            int pad=(8-6*n%8)%8;
            for(int bit=0;bit<pad;bit++) {
                byte[] malformed=frame.clone();
                malformed[malformed.length-1]|=(byte)(1<<bit);
                reject(()->new BitEngineView(malformed,count),IllegalArgumentException.class); guards++;
            }
            reject(()->new BitEngineView(new byte[frame.length+1],count),IllegalArgumentException.class); guards++;
            reject(()->new BitEngineView(new byte[frame.length-1],count),IllegalArgumentException.class); guards++;
        }
        reject(()->new BitEngineView(null,0),IllegalArgumentException.class); guards++;
        reject(()->new BitEngineView(new byte[0],-1),IllegalArgumentException.class); guards++;
        reject(()->new BitEngineView(new byte[0],Integer.MAX_VALUE),IllegalArgumentException.class); guards++;
        byte[] original=pack(0,25,46,56);
        BitEngineView view=new BitEngineView(original,4);
        java.util.Arrays.fill(original,(byte)255);
        for(int n=0;n<4;n++) {
            if(view.get(n)!=new int[]{0,25,46,56}[n])throw new AssertionError();
            guards++;
        }
        reject(()->view.get(-1),IndexOutOfBoundsException.class); guards++;
        reject(()->view.get(4),IndexOutOfBoundsException.class); guards++;
        System.out.println(guards+" Java boundary and snapshot checks passed");
    }
}
