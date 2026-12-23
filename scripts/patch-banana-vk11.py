#!/usr/bin/env python3
"""Banana en Vulkan 1.1 (Android 12 / Adreno 640 + Turnip).
El loader de Android 12 reporta instancia/dispositivo 1.1 aunque Turnip
es driver Vulkan 1.3 para Adreno 6xx: las funciones 1.2/1.3 existen como
extensiones KHR/EXT. Este parche: quita las puertas api<1.3, habilita las
extensiones equivalentes, consulta/habilita sus feature structs, aliasa
los punteros core a los KHR/EXT y relaja el readiness.
Uso: patch-banana-vk11.py <raiz del checkout de banana/oot-android>"""
import pathlib, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
def patch(rel, pairs):
    p = root / rel; s = p.read_text()
    for old, new in pairs:
        if old not in s: raise SystemExit(f'NO ENCONTRADO en {rel}: {old[:90]}')
        s = s.replace(old, new, 1)
    p.write_text(s); print('parcheado', rel)

EXTS = [
 ('VK_KHR_TIMELINE_SEMAPHORE_EXTENSION_NAME','x_tl'),('VK_KHR_DYNAMIC_RENDERING_EXTENSION_NAME','x_dr'),
 ('VK_EXT_DESCRIPTOR_INDEXING_EXTENSION_NAME','x_di'),('VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME','x_bda'),
 ('VK_KHR_SYNCHRONIZATION_2_EXTENSION_NAME','x_sync2'),('VK_EXT_EXTENDED_DYNAMIC_STATE_EXTENSION_NAME','x_eds'),
 ('VK_EXT_EXTENDED_DYNAMIC_STATE_2_EXTENSION_NAME','x_eds2'),('VK_KHR_DRAW_INDIRECT_COUNT_EXTENSION_NAME','x_dic'),
 ('VK_KHR_IMAGELESS_FRAMEBUFFER_EXTENSION_NAME','x_imgless'),('VK_EXT_SCALAR_BLOCK_LAYOUT_EXTENSION_NAME','x_scalar'),
 ('VK_KHR_SHADER_FLOAT16_INT8_EXTENSION_NAME','x_f16i8'),('VK_KHR_8BIT_STORAGE_EXTENSION_NAME','x_8bit'),
 ('VK_KHR_16BIT_STORAGE_EXTENSION_NAME','x_16bit'),('VK_EXT_SAMPLER_FILTER_MINMAX_EXTENSION_NAME','x_minmax'),
 ('VK_KHR_UNIFORM_BUFFER_STANDARD_LAYOUT_EXTENSION_NAME','x_ubl'),('VK_KHR_SPIRV_1_4_EXTENSION_NAME','x_spv14'),
 ('VK_KHR_DEPTH_STENCIL_RESOLVE_EXTENSION_NAME','x_dsr'),('VK_KHR_CREATE_RENDERPASS_2_EXTENSION_NAME','x_rp2'),
 ('VK_KHR_MAINTENANCE1_EXTENSION_NAME','x_m1'),('VK_KHR_MAINTENANCE2_EXTENSION_NAME','x_m2'),
 ('VK_KHR_MAINTENANCE3_EXTENSION_NAME','x_m3'),('VK_EXT_SUBGROUP_SIZE_CONTROL_EXTENSION_NAME','x_sgsc'),
]
ext_enable = '\n'.join(f'    int {v} = has_ext(de, nde, {k}); if ({v}) dext[ndext++] = {k};' for k, v in EXTS)

patch('dm/gfx/vk_android/vka_dev.c', [
 # 1. fuera la puerta de instancia 1.3; apiVersion = la que haya (1.1 en Android 12)
 ("""    if (api < VK_API_VERSION_1_3) { VRED("Vulkan instance %u.%u: the replay needs 1.3", VK_API_VERSION_MAJOR(api), VK_API_VERSION_MINOR(api)); return 0; }""",
  """    if (api < VK_API_VERSION_1_1) { VRED("Vulkan instance %u.%u: the replay needs 1.1 + KHR/EXT equivalents of 1.2/1.3", VK_API_VERSION_MAJOR(api), VK_API_VERSION_MINOR(api)); return 0; }   // VK11: Android 12 loader reports 1.1"""),
 ("""    VkApplicationInfo ai = {VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "nxnative", .pEngineName = "nxnative", .apiVersion = VK_API_VERSION_1_4};""",
  """    VkApplicationInfo ai = {VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "nxnative", .pEngineName = "nxnative", .apiVersion = api >= VK_API_VERSION_1_4 ? VK_API_VERSION_1_4 : api >= VK_API_VERSION_1_3 ? VK_API_VERSION_1_3 : VK_API_VERSION_1_1};   // VK11"""),
 # 2. fuera la puerta de dispositivo 1.3
 ("""    if (V.props.apiVersion < VK_API_VERSION_1_3) { VRED("device %s is Vulkan %u.%u: the replay needs 1.3", V.props.deviceName, VK_API_VERSION_MAJOR(V.props.apiVersion), VK_API_VERSION_MINOR(V.props.apiVersion)); return 0; }""",
  """    const int vk11 = V.props.apiVersion < VK_API_VERSION_1_3;   // VK11: 1.2/1.3 features via KHR/EXT extensions (Turnip on Adreno 6xx)
    if (vk11) VLOG("device %s reports Vulkan %u.%u: trying the KHR/EXT equivalents of the 1.2/1.3 features", V.props.deviceName, VK_API_VERSION_MAJOR(V.props.apiVersion), VK_API_VERSION_MINOR(V.props.apiVersion));"""),
 # 3. sitio para mas extensiones + habilitar equivalentes
 ("    const char *dext[24]; uint32_t ndext = 0;",
  "    const char *dext[64]; uint32_t ndext = 0;   // VK11: room for the KHR/EXT equivalents"),
 ("""    V.mem_budget = has_ext(de, nde, VK_EXT_MEMORY_BUDGET_EXTENSION_NAME);   // the image heap's budget, for the texture cache's limit (vka_tex.c img_limit_update)
    if (V.mem_budget) dext[ndext++] = VK_EXT_MEMORY_BUDGET_EXTENSION_NAME;""",
  """    V.mem_budget = has_ext(de, nde, VK_EXT_MEMORY_BUDGET_EXTENSION_NAME);   // the image heap's budget, for the texture cache's limit (vka_tex.c img_limit_update)
    if (V.mem_budget) dext[ndext++] = VK_EXT_MEMORY_BUDGET_EXTENSION_NAME;
    // VK11: on a 1.1-reported device the 1.2/1.3 core features live in these extensions; enable every one present
""" + ext_enable + """
    if (vk11) VLOG("vk11 extensions: timeline %d dynamicRendering %d descriptorIndexing %d bufferDeviceAddress %d sync2 %d eds %d eds2 %d drawIndirectCount %d", x_tl, x_dr, x_di, x_bda, x_sync2, x_eds, x_eds2, x_dic);"""),
 # 4. feature structs de extension consultados y encadenados cuando api<1.3
 ("""    VkPhysicalDeviceVulkan13Features f13 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, .pNext = chain};
    VkPhysicalDeviceVulkan12Features f12 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .pNext = &f13};
    VkPhysicalDeviceVulkan11Features f11 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, .pNext = &f12};
    VkPhysicalDeviceFeatures2 f2 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &f11};
    vk.vkGetPhysicalDeviceFeatures2(V.pd, &f2);""",
  """    VkPhysicalDeviceVulkan13Features f13 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES, .pNext = chain};
    VkPhysicalDeviceVulkan12Features f12 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES, .pNext = &f13};
    VkPhysicalDeviceVulkan11Features f11 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_1_FEATURES, .pNext = &f12};
    VkPhysicalDeviceFeatures2 f2 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = &f11};
    vk.vkGetPhysicalDeviceFeatures2(V.pd, &f2);
    // VK11: extension feature structs, queried directly (a 1.1-reported device may not fill the 1.2/1.3 core structs)
    VkPhysicalDeviceTimelineSemaphoreFeaturesKHR xtl = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_TIMELINE_SEMAPHORE_FEATURES_KHR};
    VkPhysicalDeviceDynamicRenderingFeaturesKHR xdr = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DYNAMIC_RENDERING_FEATURES_KHR};
    VkPhysicalDeviceDescriptorIndexingFeaturesEXT xdi = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DESCRIPTOR_INDEXING_FEATURES_EXT};
    VkPhysicalDeviceBufferDeviceAddressFeaturesKHR xbda = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_BUFFER_DEVICE_ADDRESS_FEATURES_KHR};
    VkPhysicalDeviceSynchronization2FeaturesKHR xsync = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SYNCHRONIZATION_2_FEATURES_KHR};
    VkPhysicalDeviceExtendedDynamicStateFeaturesEXT xeds = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTENDED_DYNAMIC_STATE_FEATURES_EXT};
    VkPhysicalDeviceExtendedDynamicState2FeaturesEXT xeds2 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTENDED_DYNAMIC_STATE_2_FEATURES_EXT};
    VkPhysicalDeviceShaderFloat16Int8FeaturesKHR xf16 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES_KHR};
    VkPhysicalDevice8BitStorageFeaturesKHR x8 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_8BIT_STORAGE_FEATURES_KHR};
    VkPhysicalDevice16BitStorageFeaturesKHR x16 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_16BIT_STORAGE_FEATURES_KHR};
    VkPhysicalDeviceScalarBlockLayoutFeaturesEXT xsc = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SCALAR_BLOCK_LAYOUT_FEATURES_EXT};
    VkPhysicalDeviceImagelessFramebufferFeaturesKHR xim = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_IMAGELESS_FRAMEBUFFER_FEATURES_KHR};
    VkPhysicalDeviceUniformBufferStandardLayoutFeaturesKHR xub = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_UNIFORM_BUFFER_STANDARD_LAYOUT_FEATURES_KHR};
    VkPhysicalDeviceSubgroupSizeControlFeaturesEXT xsg = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_SIZE_CONTROL_FEATURES_EXT};
    if (vk11) {
        void *xc = NULL;
#define XLINK(on, st) if (on) { (st).pNext = xc; xc = &(st); }
        XLINK(x_tl, xtl) XLINK(x_dr, xdr) XLINK(x_di, xdi) XLINK(x_bda, xbda) XLINK(x_sync2, xsync) XLINK(x_eds, xeds) XLINK(x_eds2, xeds2)
        XLINK(x_f16i8, xf16) XLINK(x_8bit, x8) XLINK(x_16bit, x16) XLINK(x_scalar, xsc) XLINK(x_imgless, xim) XLINK(x_ubl, xub) XLINK(x_sgsc, xsg)
#undef XLINK
        VkPhysicalDeviceFeatures2 q2 = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, .pNext = xc};
        vk.vkGetPhysicalDeviceFeatures2(V.pd, &q2);
        // fold the extension answers into f12/f13 so the rest of init reads one place
        if (x_tl) f12.timelineSemaphore = xtl.timelineSemaphore;
        if (x_dr) f13.dynamicRendering = xdr.dynamicRendering;
        if (x_sync2) f13.synchronization2 = xsync.synchronization2;
        if (x_di) { f12.runtimeDescriptorArray = xdi.runtimeDescriptorArray; f12.descriptorBindingPartiallyBound = xdi.descriptorBindingPartiallyBound;
                    f12.descriptorBindingSampledImageUpdateAfterBind = xdi.descriptorBindingSampledImageUpdateAfterBind; }
        if (x_bda) f12.bufferDeviceAddress = xbda.bufferDeviceAddress;
        if (x_f16i8) { f12.shaderFloat16 = xf16.shaderFloat16; f12.shaderInt8 = xf16.shaderInt8; }
        if (x_8bit) { f12.storageBuffer8BitAccess = x8.storageBuffer8BitAccess; f12.uniformAndStorageBuffer8BitAccess = x8.uniformAndStorageBuffer8BitAccess; }
        if (x_16bit) { f11.storageBuffer16BitAccess = x16.storageBuffer16BitAccess; f11.uniformAndStorageBuffer16BitAccess = x16.uniformAndStorageBuffer16BitAccess;
                       f11.storagePushConstant16 = x16.storagePushConstant16; f11.storageInputOutput16 = x16.storageInputOutput16; }
        if (x_scalar) f12.scalarBlockLayout = xsc.scalarBlockLayout;
        if (x_imgless) f12.imagelessFramebuffer = xim.imagelessFramebuffer;
        if (x_ubl) f12.uniformBufferStandardLayout = xub.uniformBufferStandardLayout;
        if (x_sgsc) { f13.subgroupSizeControl = xsg.subgroupSizeControl; f13.computeFullSubgroups = xsg.computeFullSubgroups; }
        if (x_dic) f12.drawIndirectCount = VK_TRUE;
        if (x_minmax) f12.samplerFilterMinmax = VK_TRUE;
        // device creation chain: f11 (1.1 core) + the extension structs, not the 1.2/1.3 core structs
        xbda.bufferDeviceAddressCaptureReplay = VK_FALSE; xbda.bufferDeviceAddressMultiDevice = VK_FALSE;
        // f11 -> extension structs -> the optional-feature chain built above
        void **tail = &xc; while (*tail) tail = &((VkBaseOutStructure *)*tail)->pNext; *tail = chain;
        f11.pNext = xc ? xc : chain;
        VLOG("vk11 features: timeline %d dynamicRendering %d uab %d bda %d eds %d eds2 %d", f12.timelineSemaphore, f13.dynamicRendering,
             f12.descriptorBindingSampledImageUpdateAfterBind && f12.descriptorBindingPartiallyBound && f12.runtimeDescriptorArray, f12.bufferDeviceAddress,
             xeds.extendedDynamicState, xeds2.extendedDynamicState2);
    }"""),
 # 5. alias de funciones core -> KHR/EXT tras cargar las del dispositivo
 ("""#define D(f) vk.f = (PFN_##f)vk.vkGetDeviceProcAddr(V.dev, #f);
    VKA_DEVICE_FNS(D)
#undef D""",
  """#define D(f) vk.f = (PFN_##f)vk.vkGetDeviceProcAddr(V.dev, #f);
    VKA_DEVICE_FNS(D)
#undef D
    // VK11: core 1.2/1.3 entry points under their KHR/EXT names on a 1.1-reported device
#define ALIAS(core, ext) if (!vk.core) vk.core = (PFN_##core)vk.vkGetDeviceProcAddr(V.dev, "vk" #ext);
    ALIAS(vkWaitSemaphores, WaitSemaphoresKHR) ALIAS(vkSignalSemaphore, SignalSemaphoreKHR) ALIAS(vkGetSemaphoreCounterValue, GetSemaphoreCounterValueKHR)
    ALIAS(vkCmdBeginRendering, CmdBeginRenderingKHR) ALIAS(vkCmdEndRendering, CmdEndRenderingKHR)
    ALIAS(vkGetBufferDeviceAddress, GetBufferDeviceAddressKHR)
    ALIAS(vkCmdDrawIndirectCount, CmdDrawIndirectCountKHR) ALIAS(vkCmdDrawIndexedIndirectCount, CmdDrawIndexedIndirectCountKHR)
    ALIAS(vkCmdBindVertexBuffers2, CmdBindVertexBuffers2EXT)
    ALIAS(vkCmdSetCullMode, CmdSetCullModeEXT) ALIAS(vkCmdSetFrontFace, CmdSetFrontFaceEXT) ALIAS(vkCmdSetPrimitiveTopology, CmdSetPrimitiveTopologyEXT)
    ALIAS(vkCmdSetDepthTestEnable, CmdSetDepthTestEnableEXT) ALIAS(vkCmdSetDepthWriteEnable, CmdSetDepthWriteEnableEXT)
    ALIAS(vkCmdSetDepthCompareOp, CmdSetDepthCompareOpEXT) ALIAS(vkCmdSetDepthBoundsTestEnable, CmdSetDepthBoundsTestEnableEXT)
    ALIAS(vkCmdSetStencilTestEnable, CmdSetStencilTestEnableEXT) ALIAS(vkCmdSetStencilOp, CmdSetStencilOpEXT)
    ALIAS(vkCmdSetDepthBiasEnable, CmdSetDepthBiasEnableEXT) ALIAS(vkCmdSetRasterizerDiscardEnable, CmdSetRasterizerDiscardEnableEXT)
    ALIAS(vkCmdSetPrimitiveRestartEnable, CmdSetPrimitiveRestartEnableEXT)
#undef ALIAS
    if (vk11) VLOG("vk11 entry points: waitSem %p beginRendering %p bda %p drawCount %p setCull %p", (void *)vk.vkWaitSemaphores, (void *)vk.vkCmdBeginRendering,
                   (void *)vk.vkGetBufferDeviceAddress, (void *)vk.vkCmdDrawIndirectCount, (void *)vk.vkCmdSetCullMode);"""),
])

patch('dm/gfx/vk_android/vka_readiness.c', [
 ("""    VK_EXT_CUSTOM_BORDER_COLOR_EXTENSION_NAME, VK_EXT_DEPTH_CLIP_ENABLE_EXTENSION_NAME, VK_EXT_PROVOKING_VERTEX_EXTENSION_NAME, "VK_QCOM_queue_perf_hint",""",
  """    VK_EXT_CUSTOM_BORDER_COLOR_EXTENSION_NAME, VK_EXT_DEPTH_CLIP_ENABLE_EXTENSION_NAME, VK_EXT_PROVOKING_VERTEX_EXTENSION_NAME, "VK_QCOM_queue_perf_hint",
    VK_KHR_TIMELINE_SEMAPHORE_EXTENSION_NAME, VK_KHR_DYNAMIC_RENDERING_EXTENSION_NAME, VK_EXT_DESCRIPTOR_INDEXING_EXTENSION_NAME,
    VK_KHR_BUFFER_DEVICE_ADDRESS_EXTENSION_NAME, VK_KHR_SYNCHRONIZATION_2_EXTENSION_NAME, VK_EXT_EXTENDED_DYNAMIC_STATE_EXTENSION_NAME,"""),
 # consultar features 1.2/1.3 siempre: Turnip las rellena aunque reporte 1.1
 ("    LINK(mesh, fms) LINK(placed, fmp) LINK(v13, f13) LINK(v12, f12) LINK(v12, f11)",
  "    LINK(mesh, fms) LINK(placed, fmp) LINK(1, f13) LINK(1, f12) LINK(1, f11)   // VK11: ask anyway; a 1.1-reported Turnip fills them"),
 ("    if (v12) {\n        B(\"shaderDrawParameters\"",
  "    if (1) {   // VK11\n        B(\"shaderDrawParameters\""),
 ("    if (v13) { B(\"dynamicRendering\"",
  "    if (1) { B(\"dynamicRendering\""),
])

patch('android/app/src/main/java/dev/nxnative/android/Readiness.java', [
 # Android 12 y Vulkan 1.1 dejan de ser FAIL bloqueante: el replay intenta con extensiones
 ('new Req(true, "android.sdk", "33"', 'new Req(false, "android.sdk", "31"'),
 ('new Req(true, "vk.instance", "1.3"', 'new Req(false, "vk.instance", "1.1"'),
 ('new Req(true, "vk.api", "1.3"', 'new Req(false, "vk.api", "1.1"'),
])
print('OK parche vk11 aplicado')
