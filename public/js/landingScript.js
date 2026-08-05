const CONFIG = {

desktop:{

    designHeight:1024,
    totalHeight:4096,

    back:{
        start:0,
        show:-60,
        end:-1046
    },

    middle:{
        start:471,
        show:0,
        end:-1536
    },

    front:{
        start:938,
        show:0,
        end:-2048
    },

    logo:{
        start:3071,
        show:3071,
        end:0
    }

},

tablet:{

    designHeight:547,
    totalHeight:2185

},

mobile:{

    designHeight:window.innerHeight,

    totalHeight:4096*window.innerHeight/1024

}

};

function getProfile(){

    const w=window.innerWidth;

    if(w>=1200){

        return{

            screen:854,
            total:3414

        };

    }

    if(w>=768){

        return{

            screen:547,
            total:2185

        };

    }

    return{

        screen:window.innerHeight,
        total:4096*window.innerHeight/1024

    };

};

function lerp(a,b,t){

    return a+(b-a)*t;

};

function getProgress(){

    const profile=getProfile();

    return Math.min(
        window.scrollY/
        (profile.total-profile.screen),
        1
    );

};

const back=document.querySelector(".back");
const middle=document.querySelector(".middle");
const front=document.querySelector(".front");
const logo=document.querySelector(".logo");

function update(){

    const p=getProgress();
    const logoEnd=window.innerWidth<1200
        ?(window.innerHeight-logo.offsetHeight)/2
        :0;

    let y;

    if(p<0.5){

        const t=p/0.5;

        back.style.transform=
        `translate(-50%,${lerp(0,-60,t)}px)`;

        middle.style.transform=
        `translate(-50%,${lerp(471,0,t)}px)`;

        front.style.transform=
        `translate(-50%,${lerp(938,0,t)}px)`;

        logo.style.transform=
        `translate(-50%,3071px)`;

    }

    else{

        const t=(p-0.5)/0.5;

        back.style.transform=
        `translate(-50%,${lerp(-60,-1046,t)}px)`;

        middle.style.transform=
        `translate(-50%,${lerp(0,-1536,t)}px)`;

        front.style.transform=
        `translate(-50%,${lerp(0,-2048,t)}px)`;

        logo.style.transform=
        `translate(-50%,${lerp(3071,logoEnd,t)}px)`;

    }

}

window.addEventListener("scroll",update);
window.addEventListener("resize",update);

update();

/*------------------------------------------------*/
/* 向下滾動提示箭頭：首次滾動後淡出，不再恢復          */
/*------------------------------------------------*/

(function(){

    const hint=document.getElementById("scrollHint");
    if(!hint) return;

    function hideHint(){
        if(window.scrollY>0){
            hint.classList.add("hidden");
            window.removeEventListener("scroll",hideHint);
        }
    }

    window.addEventListener("scroll",hideHint,{passive:true});

})();
