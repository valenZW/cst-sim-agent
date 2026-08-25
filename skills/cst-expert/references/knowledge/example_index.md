# CST 官方案例库索引

> 来源: CST 安装目录下 `Examples/MWS.db`（官方案例数据库）
> 总计: **158** 个案例 | 生成时间: 自动生成

---

## 总览

| 领域 | 案例数 | 主要求解器 |
|------|--------|-----------|
| 天线 / Antenna | 25 | FD (频域), TD (时域) |
| 滤波器 / Filter | 4 | FD (频域), ML (多层), TD (时域) |
| 波导 / Waveguide | 16 | FD (频域), TD (时域) |
| 谐振器 / Resonator | 1 | Eigen (本征模) |
| 微带电路 / Microstrip | 9 | TD (时域) |
| 共面波导 / Coplanar | 4 | TD (时域) |
| 同轴 / Coaxial | 3 | FD (频域), TD (时域) |
| 光学_光子学 / Photonics | 4 | TD (时域) |
| RCS_散射 / RCS | 6 | A (渐近), TD (时域) |
| EMC_EMI | 2 | TD (时域) |
| SAR_生物医学 / Biomedical | 3 | TD (时域) |
| PCB_封装_SI | 6 |  |
| FSS_超材料 | 2 | FD (频域), TD (时域) |
| 其他 / Other | 73 | A (渐近), Eigen (本征模), FD (频域), IE (积分方程), ML (多层), TD (时域) |

### 按求解器类型

| 求解器 | 案例数 |
|--------|--------|
| TD (时域) | 78 |
| FD (频域) | 26 |
| IE (积分方程) | 16 |
| Eigen (本征模) | 9 |
| A (渐近) | 8 |
| ML (多层) | 6 |

### 按网格类型

| 网格 | 案例数 |
|------|--------|
| 四面体 | 26 |
| 六面体 | 6 |
| DDM | 2 |

---

## 案例详细列表

### 天线 / Antenna (25 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 121 | Circular Patch Antenna Array (FD-TET-DDM) | FD (频域) | 四面体, DDM | 3180KB | High Frequency, Domain Decomposition |
| 133 | Multiband Dipole Array (FD-TET-DDM) | FD (频域) | 四面体, DDM | 2316KB | High Frequency, Domain Decomposition, Multiband, Multi Band, Dipole |
| 194 | 5G Antenna Array | TD (时域) |  | 1080KB | High Frequency, 5G, Nearfield Source |
| 200 | CST Phone 5G | TD (时域) |  | 1108KB | High Frequency, 5G, Phone |
| 201 | Circular Horn Antenna | TD (时域) |  | 849KB | High Frequency |
| 202 | Circular Patch Antenna | TD (时域) |  | 944KB | High Frequency |
| 203 | Dielectric Resonator Antenna | TD (时域) |  | 550KB | High Frequency |
| 204 | Dipole Antenna | TD (时域) |  | 795KB | High Frequency |
| 210 | Dipole Antenna Array Combine | TD (时域) |  | 2004KB | High Frequency |
| 211 | Dipole Antenna Array Nearfield | TD (时域) |  | 7372KB | High Frequency |
| 212 | Dipole Antenna Array Simultaneous | TD (时域) |  | 2311KB | High Frequency |
| 213 | Dipole Antenna Array | TD (时域) |  | 813KB | High Frequency |
| 214 | Dual Patch Antenna | TD (时域) |  | 1312KB | High Frequency, Circuit-EM, AC |
| 220 | Folded Patch Antenna | TD (时域) |  | 502KB | High Frequency |
| 221 | Helix Antenna | TD (时域) |  | 1967KB | High Frequency |
| 222 | Phased Array (TD) | TD (时域) |  | 5197KB | High Frequency |
| 223 | Shaped End Radiator | TD (时域) |  | 906KB | High Frequency |
| 224 | Two Slots Antenna | TD (时域) |  | 288KB | High Frequency |
| 230 | Wire Antenna | TD (时域) |  | 637KB | High Frequency |
| 340 | SAR Head Hand and Phone | TD (时域) |  | 50851KB | High Frequency |
| 342 | Patch Antenna (FD) | FD (频域) | 四面体 | 361KB | High Frequency, Tutorial |
| 343 | Patch Antenna (TD) | TD (时域) |  | 1071KB | High Frequency, Tutorial |
| 344 | Patch Antenna Array Combine |  |  | 2788KB | High Frequency, Tutorial |
| 350 | Patch Antenna Array Simultan |  |  | 932KB | High Frequency, Tutorial |
| 351 | Patch Antenna Array |  |  | 1022KB | High Frequency, Tutorial |

### 滤波器 / Filter (4 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 174 | Microstrip Bandpass | ML (多层) |  | 896KB | S-Parameter, High Frequency, Circuit, SAM |
| 331 | Waveguide Filter (DS) | TD (时域) |  | 726KB | High Frequency, S-Parameter |
| 332 | Waveguide Filter (Full) | TD (时域) |  | 984KB | High Frequency, S-Parameter |
| 361 | Narrow Band Filter | FD (频域) | 四面体 | 6595KB | High Frequency, Tutorial |

### 波导 / Waveguide (16 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 244 | Linear Taper | TD (时域) |  | 2137KB | High Frequency |
| 252 | Ring Resonator | TD (时域) |  | 5755KB | High Frequency |
| 253 | Single Bend | TD (时域) |  | 1910KB | High Frequency |
| 254 | Straight Section | TD (时域) |  | 1933KB | High Frequency |
| 311 | 3D Waveguide Path | TD (时域) |  | 557KB | High Frequency, S-Parameter |
| 312 | Circulator | TD (时域) |  | 1521KB | High Frequency, S-Parameter |
| 313 | Waveguide Junction (Optimized) | TD (时域) |  | 823KB | High Frequency, S-Parameter |
| 314 | Waveguide Junction | TD (时域) |  | 3011KB | High Frequency, S-Parameter |
| 320 | Lossy Loaded Waveguide | TD (时域) |  | 379KB | High Frequency, S-Parameter |
| 321 | MWEE Coupler | TD (时域) |  | 1479KB | High Frequency, S-Parameter |
| 322 | One Way Transmission Device | TD (时域) |  | 1266KB | High Frequency, S-Parameter |
| 323 | Orthomode Transducer | TD (时域) |  | 1412KB | High Frequency, S-Parameter |
| 324 | Plasma Applicator | TD (时域) |  | 665KB | High Frequency, S-Parameter |
| 330 | Waveguide Cross Slot Coupler | TD (时域) |  | 1064KB | High Frequency, S-Parameter |
| 364 | Magic T (FD) | FD (频域) | 四面体 | 433KB | High Frequency, Tutorial |
| 370 | Magic T (TD) | TD (时域) |  | 1247KB | High Frequency, Tutorial |

### 谐振器 / Resonator (1 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 371 | Resonator Tet | Eigen (本征模) | 四面体 | 304KB | High Frequency, Tutorial |

### 微带电路 / Microstrip (9 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 280 | Branch Line Coupler | TD (时域) |  | 978KB | High Frequency, S-Parameter |
| 281 | Circular Resonator | TD (时域) |  | 655KB | High Frequency, S-Parameter |
| 282 | Microstrip Coupler | TD (时域) |  | 7012KB | High Frequency, S-Parameter |
| 283 | Defected Ground Structure | TD (时域) |  | 1071KB | High Frequency, S-Parameter |
| 284 | Low Pass Filter (3 Stubs) | TD (时域) |  | 563KB | High Frequency, S-Parameter |
| 290 | Microstrip Radial Stub | TD (时域) |  | 1131KB | High Frequency, S-Parameter |
| 291 | Three Line Taper | TD (时域) |  | 2758KB | High Frequency, S-Parameter |
| 292 | Time Dependent Coupler | TD (时域) |  | 671KB | High Frequency, S-Parameter |
| 293 | Via Connection | TD (时域) |  | 733KB | High Frequency, S-Parameter |

### 共面波导 / Coplanar (4 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 271 | 3D Transmission Line | TD (时域) |  | 1255KB | High Frequency, S-Parameter |
| 272 | Coplanar Filter | TD (时域) |  | 6411KB | High Frequency, S-Parameter |
| 273 | Spiral Inductor (Lossy) | TD (时域) |  | 902KB | High Frequency, S-Parameter |
| 274 | Spiral Inductor | TD (时域) |  | 934KB | High Frequency, S-Parameter |

### 同轴 / Coaxial (3 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 270 | Coaxial Discontinuity | TD (时域) |  | 558KB | High Frequency, S-Parameter |
| 352 | Coaxial Connector (FD) | FD (频域) | 四面体 | 549KB | High Frequency, Tutorial |
| 353 | Coaxial Connector (TD) | TD (时域) |  | 961KB | High Frequency, Tutorial |

### 光学_光子学 / Photonics (4 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 242 | Drude Scatterer (TD) | TD (时域) |  | 622KB | High Frequency |
| 243 | Four Wave Mixer | TD (时域) |  | 5687KB | High Frequency |
| 250 | Waveguide Filter with Bandgap | TD (时域) |  | 898KB | High Frequency |
| 251 | Polarization Filter | TD (时域) |  | 562KB | High Frequency |

### RCS_散射 / RCS (6 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 66 | ISAR of a Ship | A (渐近) |  | 2902KB | High Frequency, Ship, ISAR |
| 260 | Dielectric Sphere | TD (时域) |  | 590KB | High Frequency |
| 261 | Luneburg Sphere | TD (时域) |  | 630KB | High Frequency |
| 262 | PEC Cube | TD (时域) |  | 316KB | High Frequency |
| 263 | PEC Sphere | TD (时域) |  | 457KB | High Frequency |
| 264 | Space Dependent Material Cylinder | TD (时域) |  | 469KB | High Frequency |

### EMC_EMI (2 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 234 | EMC Box | TD (时域) |  | 598KB | High Frequency |
| 240 | Anisotropic Composite Panel | TD (时域) |  | 274KB | High Frequency |

### SAR_生物医学 / Biomedical (3 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 333 | MRI Coil | TD (时域) |  | 2030KB | High Frequency, MRI |
| 334 | MRI System | TD (时域) |  | 17810KB | High Frequency, Thermal, Assembly, Coupled, Combine Results |
| 341 | Voxel Model | TD (时域) |  | 328KB | High Frequency |

### PCB_封装_SI (6 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 78 | Bending and Stackups |  |  | 2983KB | EDA, Bending, Stackup, Workflow |
| 79 | Bending k factor |  |  | 103KB | EDA, Bending |
| 90 | Computed Layers |  |  | 305KB | EDA, Python |
| 91 | Layout Parameterization |  |  | 1472KB | EDA, Python |
| 92 | Parameter Support |  |  | 93KB | EDA, Parameters, Python, Workflow |
| 373 | Via (Signal Integrity) |  |  | 2723KB | High Frequency, Tutorial |

### FSS_超材料 (2 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 354 | FSS Ring Resonator (FD) | FD (频域) | 四面体 | 544KB | High Frequency, Tutorial |
| 360 | FSS Ring Resonator (TD) | TD (时域) |  | 2913KB | High Frequency, Tutorial |

### 其他 (73 例)

| # | 标题 | 求解器 | 网格 | 大小 | 标签 |
|---|------|--------|------|------|------|
| 65 | Broadband F-Parameter of Corner Reflectors | A (渐近) |  | 3307KB | High Frequency, Asymptotic, RADAR |
| 67 | Indoor Factory Propagation | A (渐近) |  | 20879KB | High Frequency, Asymptotic, Channel Simulation, Network Simulation, MIMO |
| 68 | RCS of a Corner Reflector | A (渐近) |  | 218KB | High Frequency, Asymptotic |
| 69 | RCS of a Plate | A (渐近) |  | 114KB | High Frequency, Asymptotic |
| 75 | RCS of a Ship | A (渐近) |  | 3023KB | High Frequency, Asymptotic, Ship |
| 76 | RCS of a Sphere | A (渐近) |  | 375KB | High Frequency, Asymptotic |
| 77 | SpiralInductor |  |  | 161KB | Chip, IC, EDA |
| 93 | Brick Resonator Optimized | Eigen (本征模) | 四面体 | 141KB | High Frequency, Eigenmode, TET, Optimizer |
| 94 | Brick Resonator | Eigen (本征模) | 四面体 | 145KB | High Frequency, Eigenmode, TET |
| 100 | Cylinder Resonator | Eigen (本征模) | 四面体 | 168KB | High Frequency, Eigenmode, TET |
| 101 | Loaded Cavity ExtQ | Eigen (本征模) | 四面体 | 263KB | High Frequency, Eigenmode, TET, External Q |
| 102 | Loaded Cavity | Eigen (本征模) | 四面体 | 202KB | High Frequency, Eigenmode, TET |
| 103 | Microstrip Line | Eigen (本征模) | 四面体 | 137KB | High Frequency, Eigenmode, TET |
| 104 | Slow Wave | Eigen (本征模) | 四面体 | 299KB | High Frequency, Eigenmode, TET |
| 110 | Sphere Resonator | Eigen (本征模) | 四面体 | 220KB | High Frequency, Eigenmode, TET |
| 111 | Dielectric Filter (FD-HEX) | FD (频域) | 六面体 | 427KB | High Frequency, Frequency Domain, HEX |
| 112 | Interdigital Capacitor | FD (频域) | 六面体 | 286KB | High Frequency, Frequency Domain, HEX |
| 113 | Microstrip Capacitor (FD-HEX) | FD (频域) | 六面体 | 225KB | High Frequency, Frequency Domain, HEX, Circuit, S-Parameter, SPICE Extraction |
| 114 | Phased Array (FD-HEX) | FD (频域) | 六面体 | 354KB | High Frequency, Frequency Domain, HEX |
| 120 | Rectangular Patch Antenna (FD-HEX) | FD (频域) | 六面体 | 367KB | High Frequency, Frequency Domain, HEX |
| 122 | Circulator | FD (频域) | 四面体 | 560KB | High Frequency, Frequency Domain, TET |
| 123 | Dielectric Filter (FD-TET) | FD (频域) | 四面体 | 430KB | High Frequency, Frequency Domain, TET |
| 124 | Drude Scatterer (FD) | FD (频域) | 四面体 | 421KB | High Frequency, Frequency Domain, TET |
| 130 | Inhomogeneously Biased Circulator | FD (频域) | 四面体 | 12910KB | High Frequency, Frequency Domain, TET |
| 131 | Inhomogeneous Common Mode Choke | FD (频域) | 四面体 | 46619KB | High Frequency, Frequency Domain, TET |
| 132 | Microstrip Capacitor (FD-TET) | FD (频域) | 四面体 | 225KB | High Frequency, Frequency Domain, TET, Circuit, S-Parameter, SPICE Extraction |
| 134 | Phased Array (FD-TET) | FD (频域) | 四面体 | 326KB | High Frequency, Frequency Domain, TET |
| 140 | Rectangular Patch Antenna (FD-TET) | FD (频域) | 四面体 | 383KB | High Frequency, Frequency Domain, TET |
| 141 | T-Splitter (Sensitivity-Yield Analysis) | FD (频域) | 四面体 | 649KB | High Frequency, Frequency Domain, TET |
| 142 | Dielectric Filter (FD-HEX F-ROM) | FD (频域) |  | 575KB | High Frequency, Frequency Domain, Fast Reduced Order Model |
| 143 | Dielectric Filter (FD-TET F-ROM) | FD (频域) |  | 726KB | High Frequency, Frequency Domain, Fast Reduced Order Model |
| 144 | Antenna Placement on a Box | IE (积分方程) |  | 1312KB | High Frequency, Integral Equation |
| 150 | Characteristic Mode Analysis of a MIMO Antenna | IE (积分方程) |  | 389KB | High Frequency, Integral Equation, Characteristic Mode Analysis |
| 151 | Characteristic Mode Analysis of an M-shaped Monopole | IE (积分方程) |  | 434KB | High Frequency, Integral Equation, Characteristic Mode Analysis |
| 152 | Dipole Antenna | IE (积分方程) |  | 240KB | High Frequency, Integral Equation |
| 153 | Farfield Source Simulation | IE (积分方程) |  | 11220KB | High Frequency, Integral Equation |
| 154 | Helix Antenna | IE (积分方程) |  | 390KB | High Frequency, Integral Equation |
| 160 | Dielectric Lens | IE (积分方程) |  | 254KB | High Frequency, Integral Equation |
| 161 | Dipole on Thin Substrate Using Local Multilayer | IE (积分方程) |  | 381KB | High Frequency, Integral Equation |
| 162 | PEC Sphere | IE (积分方程) |  | 266KB | High Frequency, Integral Equation |
| 163 | Planar Horn Antenna | IE (积分方程) |  | 199KB | High Frequency, Integral Equation |
| 164 | Dipole Antennas over Real Ground | IE (积分方程) |  | 985KB | High Frequency, Integral Equation |
| 170 | RCS Calculation of a Large Transport Ship | IE (积分方程) |  | 451KB | High Frequency, Integral Equation, Ship |
| 171 | S-Parameter and Farfield Calculation of a Spiral Antenna | IE (积分方程) |  | 497KB | High Frequency, Integral Equation |
| 172 | Wire Antenna | IE (积分方程) |  | 253KB | High Frequency, Integral Equation |
| 173 | Antenna on Thin Substrate Using Local Multilayer in Presence of Frame | IE (积分方程) |  | 568KB | High Frequency, Integral Equation |
| 180 | Characteristic Mode Analysis of a Circularly Polarized Patch | ML (多层) |  | 374KB | High Frequency, Multilayer Solver, Characteristic Mode Analysis |
| 181 | Characteristic Mode Analysis of a Dipole on Substrate | ML (多层) |  | 339KB | High Frequency, Multilayer Solver, Characteristic Mode Analysis |
| 182 | Planar Antenna | ML (多层) |  | 646KB | High Frequency, Multilayer Solver |
| 183 | Planar Filter | ML (多层) |  | 386KB | High Frequency, Multilayer Solver |
| 184 | Circular Patch Antenna | ML (多层) |  | 225KB | High Frequency, Multilayer Solver |
| 190 | BGA Package |  |  | 5728KB | High Frequency, SPICE Extraction |
| 191 | Branch Line Coupler (Spice) |  |  | 2508KB | High Frequency, SPICE Extraction |
| 192 | Connector (Spice) |  |  | 5149KB | High Frequency, SPICE Extraction |
| 193 | IC Package (Spice) |  |  | 19573KB | High Frequency, SPICE Extraction, Circuit, S-Parameter |
| 231 | Connector (Digital) | TD (时域) |  | 1648KB | High Frequency, Transient, Digital |
| 232 | Differential Via Pair | TD (时域) |  | 4331KB | High Frequency, Transient, Digital, Eye Diagram, Circuit-EM |
| 233 | IC Package (Digital) | TD (时域) |  | 7691KB | High Frequency, Transient, Digital |
| 241 | Helix with Reflector | TD (时域), A (渐近), IE (积分方程) |  | 27210KB | High Frequency, Transient, Asymptotic, Integral Equation, Nearfield Source, Farfield Source, SAM |
| 294 | Connector | TD (时域) |  | 3958KB | High Frequency, Transient, S-Parameter |
| 300 | Dielectric Filter (TD) | TD (时域) |  | 808KB | High Frequency, Transient, S-Parameter |
| 301 | Dielectric Filter (TD-AR Filter) | TD (时域) |  | 940KB | High Frequency, Transient, S-Parameter |
| 302 | IC Package | TD (时域) |  | 8009KB | High Frequency, Transient, S-Parameter |
| 303 | Coax to Waveguide Transition | TD (时域) |  | 661KB | High Frequency, Transient, S-Parameter, Transition |
| 304 | Coplanar to Microstrip Transition | TD (时域) |  | 987KB | High Frequency, Transient, S-Parameter, Transition |
| 310 | Waveguide to Finline Transition | TD (时域) |  | 1075KB | High Frequency, Transient, S-Parameter, Transition |
| 362 | Planar Device (FD) | FD (频域) | 四面体 | 337KB | High Frequency, Tutorial, Planar Device, Frequency Domain, TET |
| 363 | Planar Device (TD) | TD (时域) | 六面体 | 1130KB | High Frequency, Tutorial, Planar Device, Transient, HEX |
| 372 | Waveguide Taper (Shape Optimization) | FD (频域) |  | 499KB | High Frequency, Tutorial, Frequency Domain, Fast Reduced Order Model, Non-Parametric Optimization, Shape Optimization |
| 374 | Monopole Antenna (Topology Optimization) | FD (频域) |  | 656KB | High Frequency, Tutorial, Frequency Domain, Fast Reduced Order Model, Non-Parametric Optimization, Topology Optimization |
| 379 | Excel VBA Example |  |  | 500KB | High Frequency, VBA, Excel |
| 380 | Coaxial Connector FD |  |  | 603KB | High Frequency, Workflow |
| 381 | Coaxial Connector TD |  |  | 195KB | High Frequency, Workflow |

---

### 使用说明

- **TID** 是 MWS.db 中的 thing_id，可用于通过 Python sqlite3 提取对应 .cst 文件 (BLOB)
- 求解器缩写: TD=时域, FD=频域, IE=积分方程, A=渐近, ML=多层, Eigen=本征模
- 网格缩写: 四面体=Tetrahedral, 六面体=Hexahedral, DDM=区域分解
- 每个案例包含完整的 .cst 工程文件、VBA History List 和求解器设置，可在 CST GUI 中打开查看