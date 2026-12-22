const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

module.exports = (controller) => {
  const router = express.Router();

  router.post('/api/checkout', asyncHandler(async (req, res) => {
    // Nomes abreviados fazem parte do contrato da API.
    const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body;
    const enrollmentId = await controller.checkout({ name, email, password, courseId, card });
    res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  }));

  return router;
};
