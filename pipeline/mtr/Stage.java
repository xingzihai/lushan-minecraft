import org.mtr.core.data.*;
import org.mtr.core.tool.Angle;
import org.mtr.core.simulation.Simulator;
import org.mtr.libraries.it.unimi.dsi.fastutil.objects.ObjectArrayList;
import static org.mtr.core.data.TransportMode.TRAIN;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.io.*;

class Stage {
    static final String DIM = "minecraft/overworld", CAR = "sp1900_mini_cab_1";
    static final long DAY=86400000L;
    static final String[] IDS = {"R0","C2","W1"};
    static final Map<String,Integer> CALLS = Map.of("R0",3,"C2",6,"W1",7);
    static final Map<String,Integer> DAILY = Map.of("R0",360,"C2",160,"W1",102);
    static final Map<String,Integer> COLORS = Map.of("R0",0xBA4827,"C2",0x26639D,"W1",0x16705C);
    static final Map<String,String> NAMES = Map.of("R0","牯岭环线","C2","索道通勤线","W1","如琴湖观景线");
    static final Map<String,Integer> COUNTS = Map.of("R0",16,"C2",35,"W1",19);
    static List<String> lines;
    static Method tick;
    static void check(boolean cond,String why){if(!cond)throw new IllegalStateException(why);}
    static class Box {
        long x=Long.MAX_VALUE,y=x,z=x,X=Long.MIN_VALUE,Y=X,Z=X;
        void add(Position... pp){
            for(Position p:pp){
                x=Math.min(x,p.getX()-4);X=Math.max(X,p.getX()+4);
                y=Math.min(y,p.getY()-3);Y=Math.max(Y,p.getY()+6);
                z=Math.min(z,p.getZ()-5);Z=Math.max(Z,p.getZ()+5);
            }
        }
        Position min(){return new Position(x,y,z);}
        Position max(){return new Position(X,Y,Z);}
    }
    static final Map<String,Box> boxes=new LinkedHashMap<>();
    static Position p(String[] row,int i){return new Position(Long.parseLong(row[i]),Long.parseLong(row[i+1]),Long.parseLong(row[i+2]));}
    static void line(Simulator s,List<String[]> rows,String id) {
        Route r=new Route(TRAIN,s);
        r.setName(NAMES.get(id));r.setColor(COLORS.get(id));r.setRouteNumber(id);
        var stops=new ArrayList<Platform>();
        var seen=new HashMap<String,Integer>();
        Depot d=new Depot(TRAIN,s);d.setName(id);
        for(String[] row:rows){
            if(!row[0].equals(id))continue;
            Position a=p(row,1),b=p(row,5);
            Angle start=Angle.valueOf(row[4]),end=Angle.valueOf(row[8]);
            String mode=row[9],name=row[12];
            var shape=row[10].equals("Q")?Rail.Shape.QUADRATIC:Rail.Shape.TWO_RADII;
            int rad=Integer.parseInt(row[11]);
            var styles=new ObjectArrayList<String>();styles.add("default");
            Rail rail;
            if(mode.equals("P")){
                rail=Rail.newPlatformRail(a,start,b,end,shape,rad,0,0,0,0,0,0,0,0,0,0,0,0,styles,TRAIN);
                boxes.computeIfAbsent(name,k->new Box()).add(a,b);
                Platform pl=new Platform(a,b,TRAIN,s);
                int num=seen.merge(name,1,Integer::sum);
                pl.setName(id+"-"+num);
                pl.setDwellTime(name.equals("花荫巷")&&!id.equals("W1")?20000:25000);
                s.platforms.add(pl);stops.add(pl);
            } else if(mode.equals("D")){
                rail=Rail.newSidingRail(a,start,b,end,shape,rad,0,0,0,0,0,0,0,0,0,0,0,0,styles,TRAIN);
                Box box=new Box();box.add(a,b);d.setCorners(box.min(),box.max());
                Siding si=new Siding(a,b,Math.round(rail.railMath.getLength()),TRAIN,s);
                si.setName(id+"-D1");si.setMaxVehicles(1);
                var cars=new ObjectArrayList<VehicleCar>();
                cars.add(new VehicleCar(CAR,13,2,80,-2.5,6.5,1,0));
                si.setVehicleCars(cars);
                si.setAcceleration(id.equals("R0")?0.000002:id.equals("C2")?0.0000012:0.00000085);
                si.setDeceleration(id.equals("W1")?0.000001:si.getAcceleration());
                si.setDelayedVehicleSpeedIncreasePercentage(0);si.setDelayedVehicleReduceDwellTimePercentage(0);
                s.sidings.add(si);
            } else {
                int speed=Integer.parseInt(mode);
                rail=Rail.newRail(a,start,b,end,shape,rad,0,0,0,0,0,0,0,0,0,0,0,0,styles,speed,id.equals("W1")?speed:0,false,false,true,false,true,TRAIN);
            }
            check(rail.isValid(),"invalid rail "+Arrays.toString(row));s.rails.add(rail);
        }
        if(id.equals("R0"))stops.add(stops.get(0));
        if(id.equals("W1"))for(int i=stops.size()-1;i>=0;i--)stops.add(stops.get(i));
        for(Platform st:stops)r.getRoutePlatforms().add(new RoutePlatformData(st.getId()));
        s.routes.add(r);d.getRouteIds().add(r.getId());d.setRepeatInfinitely(false);d.setUseRealTime(true);
        // Full 24-hour cycle. W1 spreads its 12 spare minutes over a day.
        int n=DAILY.get(id); long base=s.getCurrentMillis()+12000L;
        var times=new ArrayList<Long>();
        for(int j=0;j<n;j++)times.add(Math.floorMod(base+(1440L*j/n)*60000,DAY));
        Collections.sort(times);for(long tm:times)d.getRealTimeDepartures().add(tm);
        s.depots.add(d);
    }
    static Simulator open(Path target){return new Simulator(DIM,new String[]{DIM},target.resolve("mtr"),false);}
    static void sanity(Simulator s,String phase){
        check(s.stations.size()==boxes.size(),"station count");
        check(s.rails.size()==lines.stream().mapToInt(COUNTS::get).sum(),"rail count");
        for(Rail rail:s.rails)check(rail.isValid()&&rail.getStyles().contains("default"),"invalid or invisible rail");
        check(s.routes.size()==lines.size()&&s.sidings.size()==lines.size()&&s.depots.size()==lines.size(),"incomplete network");
        int expected=0;
        for(String line:lines)expected+=switch(line){case "R0"->2;case "C2"->6;default->4;};
        check(s.platforms.size()==expected,"platform count");
        System.out.printf("network,%s,rails=%d,stations=%d,platforms=%d,routes=%d%n",phase,s.rails.size(),s.stations.size(),s.platforms.size(),s.routes.size());
        for(Platform p:s.platforms)check(boxes.containsKey(p.getStationName()),"unmatched platform "+p.getName());
        for(Siding si:s.sidings){
            check(lines.contains(si.getDepotName())&&si.getName().equals(si.getDepotName()+"-D1"),"unmatched siding "+si.getName());
            check(si.getMaxVehicles()==1&&si.getVehicleCars().size()==1&&si.getVehicleCars().get(0).getVehicleId().equals(CAR),"car mismatch");
        }
        for(Depot d:s.depots){
            System.out.printf("route,%s,%s,%s,path=%d,departures=%d%n",phase,d.getName(),d.getLastGeneratedStatus(),d.getPath().size(),d.getRealTimeDepartures().size());
            check(d.getPath().size()>0&&"SUCCESSFUL".equals(String.valueOf(d.getLastGeneratedStatus())),"path "+d.getName());
            check(d.getRealTimeDepartures().size()==DAILY.get(d.getName()),"timetable");
        }
    }
    public static void main(String[] args)throws Exception{
        if(args.length!=2||(!args[0].equals("R0")&&!args[0].equals("all")&&!args[0].equals("R0C2")))throw new IllegalArgumentException("Stage.java R0|R0C2|all FRESH_FOLDER");
        lines=Arrays.asList(IDS).subList(0,args[0].equals("R0")?1:args[0].equals("R0C2")?2:3);
        Path target=Path.of(args[1]);Files.createDirectory(target);
        tick=Simulator.class.getDeclaredMethod("tick",long.class);tick.setAccessible(true);
        var rows=Files.readAllLines(Path.of("tracks.csv")).stream().skip(1).map(v->v.split(",",-1)).toList();
        Simulator s=open(target);
        for(String id:lines)line(s,rows,id);
        for(var e:boxes.entrySet()){
            Station st=new Station(s);st.setName(e.getKey());st.setCorners(e.getValue().min(),e.getValue().max());s.stations.add(st);
        }
        s.sync();for(String id:lines)Depot.generateDepotsByName(s,id);
        for(int i=0;i<100;i++)tick.invoke(s,50L);
        sanity(s,"staged");long before=s.getCurrentMillis();s.stop();
        Simulator loaded=open(target);sanity(loaded,"reopened");
        check(loaded.getCurrentMillis()==before,"simulation clock");
        test(loaded);
        System.out.println("PASS "+target);
    }
    static void test(Simulator s)throws Exception {
        long t0=s.getCurrentMillis();
        Map<String,int[]> state=new LinkedHashMap<>();for(String id:lines)state.put(id,new int[6]);
        int max=lines.contains("W1")?850:lines.contains("C2")?540:240;
        for(int i=1;i<=max*20;i++){
            tick.invoke(s,50L);long elapsed=s.getCurrentMillis()-t0;
            for(Siding siding:s.sidings){
                String name=siding.getDepotName();int[] f=state.get(name);f[5]=0;
                siding.iterateVehicles(v->{
                    check(++f[5]<=1,"too many vehicles");
                    boolean active=v.getIsOnRoute(),open=v.vehicleExtraData.getDoorMultiplier()>0;
                    check(!(open&&v.isMoving()),"door while moving "+name);
                    if(active&&f[0]==0){f[2]++;f[4]=0;System.out.printf("out,%s,%d%n",name,elapsed);}
                    if(active&&open&&f[1]==0){
                        var pos=v.getHeadPositionAndTiltAngle().position();f[4]++;
                        System.out.printf(Locale.ROOT,"open,%s,%d,%d,%.3f,%.3f,%.3f%n",name,elapsed,f[4],pos.x(),pos.y(),pos.z());
                    }
                    if(!active&&f[0]==1){
                        check(f[4]==CALLS.get(name),"stop count "+name+" "+f[4]);f[3]++;
                        System.out.printf("in,%s,%d,calls=%d%n",name,elapsed,f[4]);
                    }
                    f[0]=active?1:0;f[1]=open?1:0;
                });
            }
            if(state.values().stream().allMatch(f->f[3]>=1))return;
        }
        throw new IllegalStateException("not all vehicles have returned");
    }
}
