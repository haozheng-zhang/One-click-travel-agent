<script setup>
defineProps({ kind: String })
</script>
<template>
  <svg viewBox="0 0 480 260" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <template v-if="kind === 'lake'">
      <rect width="480" height="260" fill="#e7e9dc" />
      <circle cx="367" cy="57" r="30" fill="#e3c9a5" />
      <path d="M0 132Q61 63 133 103T292 105T480 101V260H0Z" fill="#bdcaba" />
      <path d="M0 158Q87 108 179 142T339 119T480 155V260H0Z" fill="#94ad99" />
      <path d="M0 176Q153 151 300 165T480 164V260H0Z" fill="#cfddd3" />
      <path
        d="M45 215h112m82-30h93m20 48h79M150 243h104"
        stroke="#edf0e6"
        stroke-width="2"
        opacity=".65"
      />
      <path
        d="M312 167v-26h38v26m-44-27h50l-25-11-25 11Zm7-3 18-25 18 25m-18-25v-7m-10 36v26m20-26v26"
        stroke="#596e5b"
        stroke-width="3"
        fill="#7b8d70"
      />
      <path d="M292 171h77" stroke="#738874" stroke-width="4" />
      <path
        d="M0 0q71 30 107 10m-50 9q6 44-13 90m40-86q23 38 13 65m-72-76q-7 30-21 52"
        stroke="#6d8262"
        stroke-width="3"
        fill="none"
      />
      <path
        d="M43 63q-12 7-12 26m16-9q12 9 7 27M92 41q19 8 19 25M96 60q-16 8-13 23M19 34q12 2 10 18"
        stroke="#7e936f"
        stroke-width="6"
        stroke-linecap="round"
      />
      <path d="m166 202 21 6 28-6-7 12h-32Z" fill="#8e7359" />
      <path d="m188 205 5-26m-1 2 21 23" stroke="#826a55" stroke-width="2" />
      <path d="m193 181 0 20 17 0Z" fill="#f3ead4" />
    </template>
    <template v-else-if="kind === 'mountain'">
      <rect width="480" height="260" fill="#e3e7e1" />
      <circle cx="355" cy="54" r="28" fill="#f0dcc0" />
      <path d="M0 170 110 40l95 105L290 63l130 107 60-35v125H0Z" fill="#acb9b5" />
      <path d="m73 84 37-44 41 46-31-12-11-14-14 22Z" fill="#f5f3e9" />
      <path d="M0 180 170 103l114 78 103-64 93 55v88H0Z" fill="#8ba29c" />
      <path d="M0 191q134-30 240-2t240-4v75H0Z" fill="#bdcfca" />
      <path d="M0 218q120-25 201 12t279-16v46H0Z" fill="#a9c1bb" />
      <path d="M171 205h89m30 32h118M24 238h91" stroke="#e2e8dc" stroke-width="2" />
      <path d="M0 235q80-40 164 25H0Z" fill="#7e9271" />
      <path
        d="M63 250V124m-27 29q26-29 43-11m-15-16q24-23 47-8m-48 34q36-30 57-13m-59-3q-19-29-41-20"
        stroke="#687a5d"
        stroke-width="4"
        fill="none"
      />
      <path
        d="m25 118 30 2M42 143l23-1m13-20 24-1m-21 19 28 0"
        stroke="#8d9f75"
        stroke-width="11"
        stroke-linecap="round"
      />
      <path d="M350 220v-47h42v47Z" fill="#f2ecdc" />
      <path d="m339 177 32-23 34 23Z" fill="#78877a" />
      <path d="M365 219v-22h13v22" fill="#aeb8a1" />
      <path d="m209 87 7-3 7 3m12-13 6-3 6 3" stroke="#82918a" stroke-width="2" fill="none" />
    </template>
    <template v-else>
      <rect width="480" height="260" fill="#efe5d7" />
      <circle cx="366" cy="60" r="31" fill="#e8b59d" />
      <path d="M0 160q88-90 175-34t190-30 115 52v112H0Z" fill="#b8bfaa" />
      <path d="M0 200q168-74 309-30t171-11v101H0Z" fill="#9ea98a" />
      <path d="M195 260 267 156l67 104" fill="#d8c8b3" />
      <path d="m232 260 51-104 28 104" fill="#e7d9c5" />
      <path d="M30 189h158v71H30Z" fill="#d4bc9a" />
      <path d="m9 193 80-52 117 52Z" fill="#6f7263" />
      <path d="M52 208h25v52H52Zm51 0h58v35h-58Z" fill="#a28a70" />
      <path d="M115 208v35m17-35v35m15-35v35" stroke="#d2bea2" stroke-width="3" />
      <path d="M335 171v-49h66v49m-57-49v-30h48v30m-38-30V65h28v27" fill="#b78f72" />
      <path
        d="m320 173 49-22 49 22Zm14-47 35-20 35 20Zm9-32 26-16 26 16Zm8-29 18-12 18 12Z"
        fill="#686b5c"
      />
      <path d="M369 53V37m-3 7h6" stroke="#686b5c" stroke-width="2" />
      <path
        d="M480 33q-77 20-119-23m73 27q-6 36-30 55m35-58q-35 6-55-10"
        stroke="#967a66"
        stroke-width="3"
        fill="none"
      />
      <g fill="#deb8ad">
        <circle cx="424" cy="54" r="12" />
        <circle cx="405" cy="77" r="12" />
        <circle cx="384" cy="26" r="11" />
        <circle cx="367" cy="13" r="13" />
        <circle cx="450" cy="36" r="13" />
      </g>
      <g fill="#efd0c0">
        <circle cx="412" cy="60" r="9" />
        <circle cx="397" cy="86" r="9" />
        <circle cx="397" cy="28" r="9" />
        <circle cx="453" cy="24" r="10" />
      </g>
    </template>
  </svg>
</template>
